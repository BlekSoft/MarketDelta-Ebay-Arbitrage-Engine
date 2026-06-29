from sqlalchemy.orm import Session
from services.deal_service import DealService
from repository.db_repository import DBRepository
from services.ebay_enrichment_service import EbayEnrichmentService
from watchdogs.price_watchdog import PriceWatchdog
from watchdogs.category_watchdog import CategoryWatchDog
from services.market_insights_service import MarketInsightsService
from analyzers.ebay_market_analyzer import EbayMarketAnalyzer
from scorers.simple_scorer import SimpleScorer
from watchdogs.title_watchdog import TitleWatchDog
from decision_maker.decision_maker import DecisionMaker
from message_builder.message_builder import MessageBuilder
from user_notifier.telegram_notifier import TelegramNotifier
from loguru import logger
from config.bot_config import BotConfig
from services.data_processing_service import DataProcessingService
from services.ean_resolution_service import EanResolutionService
from apis.offical_ebay_api import OfficialEbayAPI
from utils.api_limiter import ApiLimiter
from pre_filters.price_filter import PriceFilter
from download_data.download_ebay import DownloadEbay
from download_data.csv_download import CSVDownload
from fetch_data.ebay_fetch_data import EbayFetchData
from fetch_data.csv_fetch_data import CSVfetchData
from detectors.history_delta_detector import HistoryDeltaDetectorAVGPrice
from browse_filter.ebay_median_price_filter import EbayMedianPriceFilter

class ArbitragePipline:
    def __init__(self, config: BotConfig, session: Session, download_data_list: list[DownloadEbay | CSVDownload],
                 fetch_data_list: list[EbayFetchData | CSVfetchData], pre_filter: PriceFilter,
                 detector: HistoryDeltaDetectorAVGPrice, browse_filter: EbayMedianPriceFilter,
                 word_blacklist: list[str], telegram_user_list: list, blacklisted_categories: list[str]=None) -> None:
        self.config = config
        self.session = session
        self.download_data_list = download_data_list
        self.fetch_data_list = fetch_data_list
        self.pre_filter = pre_filter
        self.browse_filter = browse_filter
        self.repository = DBRepository(self.session)
        self.detector = detector
        self.deal_service = DealService(self.repository)
        self.ebay_enrichment_service = EbayEnrichmentService(self.repository, self.browse_filter)
        self.price_watchdog = PriceWatchdog(self.repository, config.price_watchdog_pct_drop)
        self.category_watchdog = CategoryWatchDog(self.repository, blacklisted_categories)
        self.ebay_market_analyzer = EbayMarketAnalyzer(config.sold_items_api_daily_limit, config.analyzer_max_age_days, repository=self.repository, session=self.session)
        self.market_insights_service = MarketInsightsService(self.repository, self.ebay_market_analyzer)
        self.simple_scorer = SimpleScorer(config.simple_scorer_target_profit, config.simple_scorer_min_str, config.simple_scorer_min_sample_size)  #STR == 100 Artikel wird statistisch in 30 Tagen verkauft
        self.title_watchdog = TitleWatchDog(word_blacklist, self.repository)
        self.message_builder = MessageBuilder()
        self.telegram_notifier = TelegramNotifier(telegram_user_list)
        self.decision_maker = DecisionMaker()
        self.data_processing_service = DataProcessingService(self.config, self.fetch_data_list, self.repository, self.download_data_list)
        self.official_ebay_api_limiter = ApiLimiter()
        self.official_ebay_api = OfficialEbayAPI(self.official_ebay_api_limiter)
        self.ean_resolution_service = EanResolutionService(self.repository, self.official_ebay_api)

    def __str__(self) -> str:
        return self.__class__.__name__

    def step_download_filter_save_products(self) -> bool:
        """Downloads fresh CSV product feeds, filters items by price boundaries, and saves them to the DB."""
        self.repository.set_all_products_inactive()
        self.session.commit()

        self.data_processing_service.run_check()  # Fetches data from CSV, filters products by min/max price, and saves shop products to the Product table
        self.session.commit()
        return True

    def step_detect_deals(self) -> None:
        """Identifies purchasing deals by comparing current prices against historical averages."""
        detected_deals = self.detector.product_detector()  # Compares current purchase price with 30-day average price, allowing drops >= 30% through #TODO: Build args for percentage?
        self.deal_service.run_check(detected_deals, self.session)  # Saves identified deals
        self.session.commit()

    def step_watchdogs(self) -> None:
        """Executes pre-filters to flag price drops, blacklisted categories, and forbidden title keywords."""
        processed_ebay_deals = self.repository.get_processed_ebay_deals()  # Fetches products with ebay_checked = 1
        self.price_watchdog.run_check(processed_ebay_deals,
                                      self.session)  # Checks if shop price dropped by 10% since last eBay check -> if yes: ebay_checked, scored_checked & sold_items_checked = 0
        self.session.commit()
        self.category_watchdog.run_check(processed_ebay_deals,
                                         self.session)  # Checks if deal category is blacklisted -> if yes: ebay_checked, scored_checked & sold_items_checked = 2
        self.session.commit()

        pending_ebay_deals = self.repository.get_pending_ebay_updates()  # Provides deals with ebay_check = 0
        self.title_watchdog.run_check(pending_ebay_deals,
                                      self.session)  # Checks for blacklist words in title -> if yes: ebay_checked, scored_checked & sold_items_checked = 2
        self.session.commit()

    def step_ebay_deal_validation(self) -> None:
        """Enriches data via the eBay API and evaluates market depth and sold items metrics."""
        pending_ebay_deals = self.repository.get_pending_ebay_updates()  # Provides deals with ebay_check = 0
        self.ebay_enrichment_service.run_check(pending_ebay_deals,
                                               self.session)  # Validates the ebay_min price using the official eBay API for the provided deals, saves them, and sets ebay_checked = 1

        pending_ebay_deals = self.repository.get_pending_ebay_sold_items_deals(
            self.config.market_insights_price_drop_pct,
            self.config.market_insights_min_listings)  # Fetches ebay_min_price deals matching criteria: detected_price delta < ebay_min_price delta -20%, and min_active_ebay_listings
        self.ean_resolution_service.run_check(pending_ebay_deals)
        self.session.commit()
        self.market_insights_service.run_check(pending_ebay_deals,
                                               self.session)  # Saves STR, Velocity, median_sale_price, stability, sample_size, and sets sold_items_check = 1

    def step_score_deals(self) -> None:
        """Calculates internal metrics scores for validated deals and flags top-tier opportunities."""
        ebay_deals = self.repository.get_ebay_deals(
            self.config.get_deals_for_scorer_min_str)  # Fetches deals with scored_checked=0 and sample_size > 5
        scored_deals = self.simple_scorer.score_product(ebay_deals)  # Scores the deals
        self.repository.update_scores(scored_deals)  # Saves the calculated scores
        self.session.commit()
        good_deals = self.decision_maker.run_check(
            scored_deals)  # Generates a list of high-quality deals based on the scores
        self.repository.update_good_deals(good_deals,
                                          good_deal_value=1)  # Sets good_deal_value=1 for high-quality deals
        self.session.commit()

    def step_send_deals_to_users(self) -> None:
        """Formats verified top deals into Telegram messages and dispatches them to channels."""
        good_deals = self.repository.get_good_deals()  # Loads deals from the DB where good_deal == 1
        messages = self.message_builder.build_message_telegram(
            good_deals)  # Generates a list of formatted deal messages
        self.telegram_notifier.notifier_user(messages)  # Sends messages from the message list to the user
        self.repository.update_deal_sent(good_deals, 1)
        self.session.commit()

    def run(self) -> bool:
        """
        Executes the complete core pipeline sequentially from data ingestion to user notification.

        Returns:
            bool: True if the pipeline completes successfully, False otherwise.
        """
        # Step 1 & 2: Download, fetch, filter, and save product data
        logger.info("Schritt 1 und 2: Download, Fetchen, Filtern und Speichern der Produkte gestartet...")
        is_success = self.step_download_filter_save_products()
        if not is_success:
            logger.critical("Pipeline abgebrochen. Produktdaten konnten nicht heruntergeladen werden.")
            return False  # Macht Sinn, hier direkt False zu returnen, um die Pipeline zu stoppen!
        logger.success("Produkte erfolgreich heruntergeladen, gefiltert und gespeichert.")

        # Step 3: Detect purchase deals and save them
        logger.info("Schritt 3: Starte Deal-Detektor (Vergleich mit historischen Preisen)...")
        self.step_detect_deals()
        logger.success("Schritt 3 erfolgreich beendet: Neue Kauf-Deals detektiert und gespeichert.")

        # Step 4: Run watchdogs (price drop evaluation, category & title blacklists)
        logger.info("Schritt 4: Führe Watchdogs aus (Preiseinbrüche & Kategorie-/Titel-Blacklists)...")
        self.step_watchdogs()
        logger.success("Schritt 4 erfolgreich beendet: Watchdog-Prüfungen abgeschlossen.")

        # Step 5: Validate pending deals via eBay API & Sold Items market depth
        logger.info("Schritt 5: Validiere offene Deals gegen die eBay-API & Marktdaten (STR, Velocity)...")
        self.step_ebay_deal_validation()
        logger.success("Schritt 5 erfolgreich beendet: eBay-Validierung und Marktanalyse abgeschlossen.")

        # Step 6: Score validated deals and execute decision-making
        logger.info("Schritt 6: Berechne Deal-Scores und treffe Kaufentscheidungen...")
        self.step_score_deals()
        logger.success("Schritt 6 erfolgreich beendet: Scoring abgeschlossen und Top-Deals markiert.")

        # Step 7: Build notification templates and dispatch deals to users
        logger.info("Schritt 7: Generiere Benachrichtigungen und sende Top-Deals an Nutzer...")
        self.step_send_deals_to_users()
        logger.success("Schritt 7 erfolgreich beendet: Telegram-Versand abgeschlossen.")

        return True







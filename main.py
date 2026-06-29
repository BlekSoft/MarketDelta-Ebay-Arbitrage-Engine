from pipeline.arbitrage_pipline import ArbitragePipline
from download_data.csv_download import CSVDownload
from fetch_data.csv_fetch_data import CSVfetchData
from pre_filters.price_filter import PriceFilter
from detectors.history_delta_detector import HistoryDeltaDetectorAVGPrice
from browse_filter.ebay_median_price_filter import EbayMedianPriceFilter
from loguru import logger
from database.db_setup import init_db
from log.logger import start_logger
from database.db_setup import create_session
from config.bot_config import BotConfig
from apis.offical_ebay_api import OfficialEbayAPI
from utils.api_limiter import ApiLimiter

config = BotConfig(detector_price_pct_drop=0,
                   price_filter_max_price=0,
                   price_filter_min_price=0,
                   price_watchdog_pct_drop=0,
                   market_insights_price_drop_pct=0,
                   analyzer_max_age_days=0,
                   simple_scorer_min_str=0,
                   simple_scorer_target_profit=0,
                   market_insights_min_listings=0,
                   get_deals_for_scorer_min_str=0,
                   simple_scorer_min_sample_size=0,
                   sold_items_api_daily_limit=0,
                   detector_time_window_days=0
                   )

#TODO Requirements.txt erstellen

# ==============================================================================
# BOT CONFIGURATION PARAMETERS EXPLANATION
# ==============================================================================
#
# 1. DETECTOR & TIME WINDOWS (Data Ingestion)
#    - detector_time_window_days:
#      Defines the lookback window (in days) for fetching and tracking newly
#      ingested wholesale deals.
#    - detector_price_pct_drop:
#      The initial required discount threshold. A product is only ingested if
#      its wholesale price drops by at least 20% against its historical baseline.
#
# 2. PRICE FILTERS (Strict Boundary Constraints)
#    - price_filter_min_price & price_filter_max_price:
#      The hard financial boundaries for items. Filters out low-margin products
#      (< 50€) and mitigates capital risk by excluding high-ticket items (> 200€).
#
# 3. WATCHDOGS (Continuous Re-evaluation & Delta Tracking)
#    - price_watchdog_pct_drop:
#      Triggers an immediate re-evaluation routine if an already monitored
#      marketplace asset experiences an additional sudden price drop of 10%+.
#    - market_insights_price_drop_pct:
#      The minimum required profit cushion. The deal price must be at least
#      15% lower than the calculated current secondary market value.
#
# 4. MARKET INSIGHTS & API INTEGRATION (Liquidity & Rate-Limiting)
#    - market_insights_min_listings:
#      Ensures basic marketplace liquidity. A product must have at least 4
#      active competitor listings to be considered a live, tradeable market.
#    - simple_scorer_min_sample_size:
#      Statistical data safety. Requires a minimum historical sample size of
#      10 completed ("Sold Items") transactions to calculate reliable metrics.
#    - analyzer_max_age_days:
#      Data expiration constraint. Restricts historical sales analysis to the
#      last 70 days to prevent outdated seasonal trends from distorting accuracy.
#    - sold_items_api_daily_limit:
#      Budget and quota protection. Explicitly caps outgoing market API requests
#      to 50 per day to strictly prevent platform rate-limiting penalties.
#
# 5. SCORING MECHANISMS (Statistical Arbitrage Selection)
#    - get_deals_for_scorer_min_str:
#      Pre-filtering phase. Only promotes candidate deals to the final scoring
#      engine if they possess a baseline Sell-Through-Rate (STR) of at least 30%.
#    - simple_scorer_min_str:
#      The hard quality gate for execution. Restricts final output channels exclusively
#      to highly liquid items with a Sell-Through-Rate exceeding 50%.
#    - simple_scorer_target_profit:
#      Net margin threshold. Directs the algorithm to favor flips that yield a
#      calculated minimum target profit of X€ after estimated transactional costs.
#
# ==============================================================================

session = create_session()

def main() -> None:
    init_db()
    start_logger()
    api_limiter = ApiLimiter()
    official_ebay_api = OfficialEbayAPI(api_limiter)
    download_data_list = [CSVDownload("your_feed_url")] # Insert your feed URL
    fetch_data_list = [CSVfetchData()]
    pre_filter = PriceFilter(min_threshold=config.price_filter_min_price, max_threshold=config.price_filter_max_price)
    detector = HistoryDeltaDetectorAVGPrice(price_pct_drop=config.detector_price_pct_drop, time_window_days=config.detector_time_window_days,
                                            session=session)
    browse_filter = EbayMedianPriceFilter(ebay_api=official_ebay_api)
    word_blacklist = [""]
    blacklisted_categories = [""] # Insert ebay category ids
    telegram_user_list = [""] # Insert your telegram id


    pipeline = ArbitragePipline(config=config, session=session, download_data_list=download_data_list, fetch_data_list=fetch_data_list, pre_filter=pre_filter,
                                detector=detector,
                                browse_filter=browse_filter, word_blacklist=word_blacklist,
                                blacklisted_categories=blacklisted_categories,
                                telegram_user_list=telegram_user_list)

    try:
        logger.info("==== Pipeline gestartet ====")
        result = pipeline.run()
        if result:
            logger.success("=== Pipeline erfolgreich durchgelaufen ===")
    except KeyboardInterrupt:
        logger.info("=== Pipeline vom User unterbrochen ===")
    except Exception as e:
        logger.exception(f"Fehler in der Pipeline: {e}")


if __name__ == "__main__":
    main()




from collections import defaultdict
from sqlalchemy import update, bindparam
from loguru import logger
from sqlalchemy import select, func
from sqlalchemy.orm import joinedload, defer, Session
from database.db_models import Product, PriceHistory, DetectedDeal, SoldItemsApiHistory, PriceHistoryEbay, ProductEbay, \
    ProductEbayBWare, PriceHistoryEbayBWare
from models.deal_scores import DealScores
from models.ebay_comparison import EbayComparison
from models.ebay_market_research import EbayMarketResearch
from models.ebay_price_result import EbayPriceResult
from models.ebay_sold_items import EbaySoldItems
from models.product_data import ProductData
from models.tables_model import TableModel, ALL_MARKETS, TABLES_EBAY, TABLES_EBAY_BWARE
from models.ebay_ean import EbayEan
from typing import cast

class DBRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save_product_supplier(self, products: list[ProductData]) -> tuple[int, int, int]:
        """Cleans incoming EANs, resolves records via local cache or DB query, updates fluctuating price metrics, and records historical price trends."""
        count_new_products = 0
        count_updatet_products = 0
        count_invalid_ean = 0
        used_products = {}

        if products is None or len(products) == 0:
            return 0, 0, 0

        for p in products:
            ean_clean = str(p.ean).strip().split(".")[0] if p.ean else ""
            if not ean_clean or len(ean_clean) < 7 or ean_clean.lower() in ["none", "nan",
                                                                            "null"] or not ean_clean.isdigit():
                count_invalid_ean += 1
                continue

            # USED PRDOCUTS (CACHE)
            if ean_clean in used_products:
                product = used_products[ean_clean]
                product.is_active = True

                if product.total_price != p.total_price:
                    count_updatet_products += 1
                    product.price = p.price
                    product.url = p.url
                    product.total_price = p.total_price
                    new_history = PriceHistory(price=p.price, product=product)
                    self.session.add(new_history)
                continue

            product = self.session.execute(select(Product).filter_by(ean=ean_clean)).scalars().first()

            # NEW PRODUCT
            if product is None:
                count_new_products += 1
                product = Product(
                    product_index=p.product_index,
                    ean=ean_clean,
                    brand=p.brand,
                    url=p.url,
                    title=p.title,
                    merchant=p.merchant,
                    price=p.price,
                    delivery_cost=p.delivery_cost,
                    total_price=p.total_price,
                    is_active=True
                )
                self.session.add(product)

            else:
                product.is_active = True

                if product.total_price != p.total_price:
                    count_updatet_products += 1
                    product.price = p.price
                    product.url = p.url
                    product.total_price = p.total_price
                    new_history = PriceHistory(price=p.price, product=product)
                    self.session.add(new_history)

            used_products[ean_clean] = product

        return count_new_products, count_updatet_products, count_invalid_ean

    def save_product_ebay(self, products: list[ProductData]) -> tuple[int, int, int]:
        """Segregates standard and B-grade merchant items to execute specific table routing pipelines."""
        new_products = [p for p in products if p.condition == 'Neu']
        bware_products = [p for p in products if p.condition == 'Neu: Sonstige (siehe Artikelbeschreibung)']

        new_products_count, updatet_products_count, invalid_ean_count = self._save_execute_ebay(new_products,
                                                                                                TABLES_EBAY)
        new_products_count_bware, updatet_products_count_bware, invalid_ean_count_bware = self._save_execute_ebay(
            bware_products, TABLES_EBAY_BWARE)

        return (new_products_count + new_products_count_bware, updatet_products_count +
                updatet_products_count_bware, invalid_ean_count + invalid_ean_count_bware)

    def _save_execute_ebay(self, products: list[ProductData], table_model: TableModel) -> tuple[int, int, int]:
        """Isolates the absolute lowest target baseline offer per EPID and synchronizes target entry states within target database models."""
        count_new_products = 0
        count_updatet_products = 0
        best_prices = {}
        if not products:
            return 0, 0, 0

        # SAVE BEST PRICE PER EPID IN CACHE
        for p in products:
            total_price = p.total_price
            epid = p.epid
            if not epid or not total_price:
                continue
            if epid not in best_prices or best_prices[p.epid].total_price > total_price:
                best_prices[p.epid] = p

        for epid, p in best_prices.items():

            product = self.session.execute(
                select(table_model.table).where(table_model.table.epid == epid)).scalars().first()

            # NEW PRODUCT
            if product is None:
                count_new_products += 1
                product = table_model.table(
                    epid=epid,
                    url=p.url,
                    item_id=p.item_id,
                    title=p.title,
                    price=p.price,
                    delivery_cost=p.delivery_cost,
                    total_price=p.total_price,
                    condition=p.condition,
                    category_id=p.category_id,
                    category_name=p.category_name,
                    is_active=True

                )
                self.session.add(product)
                new_history = table_model.table_history(price=p.price, product=product)
                self.session.add(new_history)
            else:
                product.is_active = True

                # EXISTING PRODUCT
                if p.total_price != product.total_price:
                    count_updatet_products += 1
                    product.price = p.price
                    product.total_price = p.total_price
                    product.url = p.url
                    product.is_active = True
                    new_history = table_model.table_history(price=p.price, product=product)
                    self.session.add(new_history)

        return count_new_products, count_updatet_products, 0

    def get_pending_ebay_updates(self) -> list[DetectedDeal]:
        """Fetches detected deal items requiring an initial validation check while eagerly loading contextual relationship structures."""
        logger.info(f"Pending Ebay Deals laden gestartet")
        loader_options = [joinedload(a.relations_attr) for a in ALL_MARKETS]
        pending_ebay_deals = cast(
            list[DetectedDeal],
            self.session.execute(
                select(DetectedDeal)
                .options(*loader_options)
                .where(DetectedDeal.ebay_checked == 0)
            ).scalars().all()
        )

        logger.success(f"{len(pending_ebay_deals)} pending ebay Deals wurden geladen.")
        return pending_ebay_deals

    def update_ebay_prices(self, results: list[EbayPriceResult]) -> None:
        """Updates baseline secondary market parameters and sets tracking reference parameters for subsequent check tracking sweeps."""
        for r in results:
            self.session.execute(update(DetectedDeal)
                                 .where(DetectedDeal.id == r.product_id).values(ebay_median_price=r.ebay_median_price,
                                                                                ebay_category_id=r.ebay_category_id,
                                                                                ebay_category_name=r.ebay_category_name,
                                                                                detected_price_last_ebay_check=DetectedDeal.detected_price,
                                                                                active_ebay_listings=r.active_ebay_listings,
                                                                                ebay_search_title=r.ebay_search_title))

    def update_market_data(self, results: list[EbayMarketResearch]) -> None:
        """Persists detailed liquidity data, turnover metrics, and velocity tracking indexes directly inside target deal model records."""
        for r in results:
            self.session.execute(update(DetectedDeal)
                                 .where(DetectedDeal.id == r.product_id).values(sell_through_rate=r.sell_through_rate,
                                                                                market_stability=r.stability,
                                                                                sales_velocity=r.velocity,
                                                                                competition_count=r.competition,
                                                                                analysis_sample_size=r.sample_size,
                                                                                median_sale_price=r.median_sale_price,

                                                                                days_to_sell=r.days_to_sell,
                                                                                potential_profit=r.potential_profit))

    def save_new_deal(self, d_id: str, avg_price: float, tables: TableModel) -> DetectedDeal:
        """Instantiates and registers a completely new tracking index record bound to an explicitly defined inventory source table."""
        new_deal = DetectedDeal(avg_price=avg_price)
        setattr(new_deal, tables.product_id, d_id)
        self.session.add(new_deal)
        return new_deal

    @staticmethod
    def update_new_deal(price: float, existing_deal: DetectedDeal, avg_price: float) -> None:
        """Updates target listing values and resets processing control flags when encountering underlying price variances."""
        if existing_deal.detected_price != price:
            existing_deal.score_profit = 0
            existing_deal.score_overall = 0
            existing_deal.scored_checked = 0
            existing_deal.last_price_change = func.now()

        existing_deal.avg_price = avg_price
        existing_deal.detected_price = price
        existing_deal.timestamp = func.now()

    def get_deal_by_product_id(self, product_id: str, tables: TableModel) -> DetectedDeal:
        """Queries persistent records to extract a specific tracker instance via polymorphic product relation values."""
        target_column = getattr(DetectedDeal, tables.product_id)
        return self.session.execute(select(DetectedDeal)
                                    .where(target_column == product_id)).scalar_one_or_none()

    def get_deal_avg_price(self, product_id, tables: TableModel) -> list:
        """Aggregates historical time-series ledger entities to compute the absolute mean price index for a product."""
        return self.session.execute(select(func.avg(tables.table_history.price))
                                    .where(tables.table_history.product_id == product_id)).scalar()

    def get_processed_ebay_deals(self) -> list[DetectedDeal]:
        """Loads active deals that have successfully completed the initial verification pass while skipping heavy tracking parameters."""
        logger.info("Processed Ebay Deals werden geladen.")
        processed_ebay_deals = cast(list[DetectedDeal], self.session.execute(select(DetectedDeal)
                                                                             .where(DetectedDeal.ebay_checked == 1)
                                                                             .options(
            defer(DetectedDeal.last_ebay_check))).scalars().all()
                                    )
        logger.success(f"Processed Ebay Deals laden beendet. Gefundene Deals: {len(processed_ebay_deals)}")
        return processed_ebay_deals

    @staticmethod
    def update_ebay_checked_value(d: DetectedDeal, ebay_checked_value: int) -> None:
        """Updates the internal routing control flag state responsible for managing core validation layers."""
        d.ebay_checked = ebay_checked_value

    @staticmethod
    def update_sold_items_checked_value(d: DetectedDeal, sold_items_checked_value: int) -> None:
        """Sets state bits managing advanced secondary market validation pipeline processes."""
        d.sold_items_checked = sold_items_checked_value

    @staticmethod
    def update_scored_checked_value(d: DetectedDeal, scored_checked_value: int) -> None:
        """Saves processing state updates flags managing downstream metric calculation scoring passes."""
        d.scored_checked = scored_checked_value

    def get_pending_ebay_sold_items_deals(self, price_pct_drop: int, min_active_ebay_listings: int) -> list[
        DetectedDeal]:
        """Filters data structures to locate items matching active competition minimums and deep percentage spread parameters."""
        logger.info(f"Pending ebay deals für sold items gestartet mit Price Drop Threshold: {price_pct_drop}%")
        pending_ebay_deals = cast(list[DetectedDeal], self.session.execute(select(DetectedDeal)
                                                                           .where(DetectedDeal.ebay_median_price > 0,
                                                                                  DetectedDeal.sold_items_checked == 0,
                                                                                  DetectedDeal.active_ebay_listings >= min_active_ebay_listings,
                                                                                  (
                                                                                              DetectedDeal.detected_price - DetectedDeal.ebay_median_price)
                                                                                  / DetectedDeal.ebay_median_price * 100.0 < -price_pct_drop)).scalars().all()
                                  )
        logger.success(f"{len(pending_ebay_deals)} Deals wurden geladen.")
        return pending_ebay_deals

    @staticmethod
    def update_ebay_checked_value_batches(batch: list[DetectedDeal], ebay_checked_value: int) -> None:
        """Processes large arrays to simultaneously update API tracking bits and refresh evaluation time marks."""
        logger.info(
            f"Update ebay_checked value batches gestartet. Wert: ebay_checked = {ebay_checked_value} für {len(batch)} Batches")
        for b in batch:
            b.ebay_checked = ebay_checked_value
            b.last_ebay_check = func.now()
        logger.success("Update ebay_checked value batches beendet.")

    @staticmethod
    def update_sold_items_checked_value_batches(batch: list[DetectedDeal],
                                                sold_items_checked_checked_value: int) -> None:
        """Executes bulk block-array updates setting advanced market index states and logging operational trace stamps."""
        logger.info(
            f"Update sold_items_checked value batches gestartet. Wert: sold_items_checked = {sold_items_checked_checked_value} für {len(batch)} Batches")
        for b in batch:
            b.sold_items_checked = sold_items_checked_checked_value
            b.last_sold_item_check = func.now()
        logger.success("Update sold_items_checked value beendet.")

    @staticmethod
    def get_competition(sold_items: list[EbaySoldItems]) -> int | None:
        """Counts individual unique competitor identifiers to gauge market congestion metrics."""
        if not sold_items:
            return None

        return len({s.item_id for s in sold_items if s.item_id})

    def get_ebay_deals(self, min_sell_through_rate: int) -> list[DetectedDeal]:
        """Retrieves unscored records that comfortably fulfill established liquidity index benchmarks."""
        logger.info("Lade Ebay Deals für Scoring...")
        ebay_deals = cast(list[DetectedDeal], self.session.execute(select(DetectedDeal)
                                                                   .where(DetectedDeal.scored_checked == 0,
                                                                          DetectedDeal.sell_through_rate > min_sell_through_rate,
                                                                          DetectedDeal.analysis_sample_size >= 5)).scalars().all()
                          )
        logger.success(f"{len(ebay_deals)} Ebay Deals wurden geladen.")
        return ebay_deals

    def update_scores(self, results: list[DealScores]) -> None:
        """Commits an array of calculated weighted scoring matrix values onto targeting database entities."""
        logger.info(f"Update Scores mit {len(results)} Resultaten gestartet.")
        count_results = 0
        for r in results:
            count_results += 1

            self.session.execute(update(DetectedDeal).where(DetectedDeal.id == r.product_id).values(
                scored_checked=1, score_profit=r.score_profit, score_str=r.score_STR, score_stability=r.score_stability,
                score_competition=r.score_competition, score_velocity=r.score_velocity,
                score_confidence=r.score_confidence,
                score_overall=r.score_overall
            ))
        logger.success(f"Update Scores beendet. {count_results} Resultate wurde geupdatet.")

    def update_good_deals(self, deals: list[DealScores], good_deal_value: int) -> None:
        """Flags high-grade items passing custom score evaluation criteria to allow message extraction workflows."""
        logger.info(f"Gute Deals update gestartet. {len(deals)} Deals in der Warteschlange...")
        deal_count = 0
        for d in deals:
            self.session.execute(update(DetectedDeal).where(DetectedDeal.id == d.product_id).values(
                good_deal=good_deal_value
            ))
            deal_count += 1
        logger.success(f"Deals update beendet. Es wurden {deal_count} Deals geupdatet.")

    def get_good_deals(self) -> list[DetectedDeal]:
        """Extracts top-tier validated deal models that have not yet been dispatched into communication streams."""
        logger.info("Gute bewertete Deals werden geladen.")
        good_deals = cast(list[DetectedDeal], self.session.execute(select(DetectedDeal)
                                                                   .where(DetectedDeal.good_deal == 1,
                                                                          DetectedDeal.deal_sent == 0)).scalars().all()
                          )
        logger.success(f"{len(good_deals)} gut bewertete Deals wurden geladen.")
        return good_deals

    def set_all_products_inactive(self) -> None:
        """Resets tracking bits to mark all existing items as globally inactive prior to incoming feed processing sweeps."""
        self.session.execute(update(Product).values(is_active=False))

    def save_deals_sold_items_history(self, deal: DetectedDeal, keyword: str, results: int) -> None:
        """Appends structural snapshots to a local persistent logging ledger for tracing overall external API performance data."""
        ean = getattr(deal.product, 'ean', None)
        epid = getattr(deal.product, 'epid', None)

        product = SoldItemsApiHistory(
            ean=ean,
            epid=epid,
            title=deal.product.title,
            product_id=deal.id,
            search_keyword=keyword,
            results=results,
            timestamp=func.now()
        )

        self.session.add(product)

    def update_deal_sent(self, deals: list[DetectedDeal], deal_sent_value: int) -> None:
        """Updates the transmission state flag for a collection of detected deals to prevent duplicate notifications."""
        logger.info(f"Gesendete Deals update gestartet. {len(deals)} Deals in der Warteschlange...")
        deal_count = 0
        for d in deals:
            self.session.execute(update(DetectedDeal).where(DetectedDeal.id == d.id).values(
                deal_sent=deal_sent_value
            ))
            deal_count += 1
        logger.success(f"Es wurden {deal_count} gesendete Deals geupdatet.")

    def save_ebay_ean(self, deals: list[EbayEan]) -> None:
        """Sorts incoming EAN arrays by underlying class signatures to perform targeted database updates."""
        logger.info(f"Eans speichern für {len(deals)} gestartet...")
        count_saved_all_deals = 0
        grouped_deals = defaultdict(list)
        for d in deals:
            table_key = d.table.table.__name__
            grouped_deals[table_key].append(d)

        for table, deals in grouped_deals.items():
            count_saved_deals = self._save_ebay_ean_execute(deals)
            count_saved_all_deals += count_saved_deals
        logger.success(f"Eans speichern beendet. Gespeicherte Eans: {count_saved_all_deals} (können auch None sein.)")

    def _save_ebay_ean_execute(self, deals: list[EbayEan]) -> int:
        """Executes atomic SQL statements to bind global barcode identifiers onto dynamic target records."""
        count_saved_deals = 0
        if not deals:
            return 0
        table = deals[0].table.table
        for d in deals:
            stmt = update(table).where(table.id == d.id).values(ean=d.ean)
            self.session.execute(stmt)
            count_saved_deals += 1
        return count_saved_deals
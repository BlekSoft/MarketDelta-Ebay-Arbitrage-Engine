from core.interfaces import Service
from loguru import logger
from database.db_models import DetectedDeal
from repository.db_repository import DBRepository
from analyzers.ebay_market_analyzer import EbayMarketAnalyzer
from sqlalchemy.orm import Session

class MarketInsightsService(Service):
    def __init__(self, repository: DBRepository, analyzer: EbayMarketAnalyzer) -> None:
        self.repository = repository
        self.analyzer = analyzer
        logger.debug(f"Market Insight Service initialisiert. Werte: repository: {self.repository} analyzer: {self.analyzer}")

    def run_check(self, deals: list[DetectedDeal], session: Session) -> None:
        """Evaluates historical secondary market sales activity in tight batch chunks to persist liquidity metrics and volume indicators."""
        chunk_size = 5
        logger.info(f"Market Insight Service gestartet. {len(deals)} Deals werden in {chunk_size} Chunks verarbeitet.")
        count_result = 0
        for i in range(0, len(deals), chunk_size):
            deals_chunk = deals[i:i + chunk_size]
            try:
                result_analyzer = self.analyzer.analyze_product(deals_chunk)

                if result_analyzer:
                    for res in result_analyzer:
                        if res.median_sale_price is not None:
                            self.repository.update_market_data([res])
                            count_result += 1
                        else:
                            logger.warning(
                                f"Produkt '{res.title}' hatte keine Verkäufe auf eBay und wird nicht als Market Data gespeichert.")

                self.repository.update_sold_items_checked_value_batches(deals_chunk, 1)
                session.commit()

            except Exception as e:
                session.rollback()
                logger.error(f"Fehler in MarketInsightService: {e}")

        logger.info(
            f"Market Insight Service beendet. {count_result} von {len(deals)} deals wurden gefunden und gespeichert.")
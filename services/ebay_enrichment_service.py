from core.interfaces import Service
from loguru import logger
from repository.db_repository import DBRepository
from database.db_models import DetectedDeal
from browse_filter.ebay_median_price_filter import EbayMedianPriceFilter
from sqlalchemy.orm import Session


class EbayEnrichmentService(Service):
    def __init__(self, repository: DBRepository, browse_filter: EbayMedianPriceFilter) -> None:
        self.repository = repository
        self.browse_filter = browse_filter
        logger.debug(f"Ebay Enrichment Service initialisiert. Werte: browse_filter: {self.browse_filter} repository: {self.repository}")

    def run_check(self, deals: list[DetectedDeal], session: Session) -> None:
        """Processes marketplace listings in structured chunks to fetch and merge active metadata pricing updates within atomic database transactions."""
        chunk_size = 50
        logger.info(f"Ebay Enrichment Serice gestartet. chunk_size: {chunk_size}")
        count_result_prices = 0
        for i in range(0, len(deals), chunk_size):
            deals_chunk = deals[i:i + chunk_size]
            try:
                logger.info(
                    f"Ebay Browse Filter gestartet {i + len(deals_chunk)} von {len(deals)} chunk_size: {chunk_size}")
                result_ebay_prices = self.browse_filter.filter_product(deals_chunk)
                if result_ebay_prices:
                    count_result_prices += len(result_ebay_prices)
                    self.repository.update_ebay_prices(result_ebay_prices)
                    logger.success(
                        f"Batch von Ebay Browser Filter gespeichert {i + len(deals_chunk)} von {len(deals)} chunk_size: {chunk_size}")
                self.repository.update_ebay_checked_value_batches(deals_chunk, 1)
                session.commit()
            except Exception as e:
                session.rollback()
                logger.error(f"Fehler beim speichern: {e}")

        logger.success(f"Ebay Enrichment Service beendet. {count_result_prices} Preise zu {len(deals)} Deals gefunden.")
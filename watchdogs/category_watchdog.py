from core.interfaces import WatchDog
from loguru import logger
from sqlalchemy.orm import Session
from database.db_models import DetectedDeal
from repository.db_repository import DBRepository


class CategoryWatchDog(WatchDog):
    def __init__(self, repository: DBRepository, blacklisted_categories: list[str]) -> None:
        self.repository = repository
        self.blacklisted_categories_set = set(blacklisted_categories) if blacklisted_categories else None
        logger.debug(f"Category Watchdog initialisert. Länge blacklisted_categories: {len(self.blacklisted_categories_set) if self.blacklisted_categories_set else 'Keine Kategorie Blacklist geladen'}")

    def run_check(self, processed_ebay_deals: list[DetectedDeal], session: Session) -> None:
        """Evaluates processed deals against a blacklisted category filter to instantly lock and isolate non-compliant marketplace records."""
        logger.info(f"Category Watchdog gestartet. Mit {len(processed_ebay_deals)} processed ebay deals.")
        if self.blacklisted_categories_set is None:
            return
        blacklisted_deals_count = 0
        for d in processed_ebay_deals:
            if d.ebay_category_id in self.blacklisted_categories_set:
                blacklisted_deals_count += 1
                self.repository.update_ebay_checked_value(d, ebay_checked_value=2)
                self.repository.update_sold_items_checked_value(d, sold_items_checked_value=2)
                self.repository.update_scored_checked_value(d, scored_checked_value=2)
        logger.info(f"Category Watchdog beendet. {blacklisted_deals_count} Deals wurden geblacklistet.")
from core.interfaces import WatchDog
from loguru import logger
from sqlalchemy.orm import Session
from database.db_models import DetectedDeal
from repository.db_repository import DBRepository


class PriceWatchdog(WatchDog):
    def __init__(self, repository: DBRepository, price_pct_drop: int) -> None:
        self.repository = repository
        self.price_pct_drop = price_pct_drop
        logger.debug(f"PriceWatchdog initialisert. Werte: threshold: {self.price_pct_drop}%")

    def run_check(self, processed_ebay_deals: list[DetectedDeal], session: Session) -> None:
        """Calculates shifts between the baseline detected price and the prior recorded snapshot to force re-evaluation routines on deep percentage drops."""
        logger.info(f"PriceWatchdog gestartet für {len(processed_ebay_deals)} processed ebay deals")
        good_delta_count = 0
        for d in processed_ebay_deals:
            if self.invalid(d.detected_price) or self.invalid(d.detected_price_last_ebay_check):
                continue
            delta_percent = (
                                        d.detected_price - d.detected_price_last_ebay_check) / d.detected_price_last_ebay_check * 100
            if delta_percent < -self.price_pct_drop:
                good_delta_count += 1
                self.repository.update_ebay_checked_value(d, ebay_checked_value=0)
                self.repository.update_sold_items_checked_value(d, sold_items_checked_value=0)
                self.repository.update_scored_checked_value(d, scored_checked_value=0)
        logger.info(
            f"PriceWatchdog beendet. {good_delta_count} Deals hatten eine Preisänderung um mindest {self.price_pct_drop}%")

    @staticmethod
    def invalid(value: float) -> bool:
        """Evaluates whether a target monetary price parameter contains uninitialized or negative numeric values."""
        return value is None or value <= 0
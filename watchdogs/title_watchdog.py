from core.interfaces import WatchDog
from loguru import logger
from repository.db_repository import DBRepository
from database.db_models import DetectedDeal
from sqlalchemy.orm import Session

class TitleWatchDog(WatchDog):
    def __init__(self, blacklist: list[str], repository: DBRepository) -> None:
        self.blacklist = blacklist
        self.repository = repository
        self.blacklist = set(word.lower() for word in blacklist)
        logger.debug(f"Title WatchDog initialisiert. Länge der Wörter Blacklist: {len(blacklist) if blacklist else 'keine Blacklist vorhanden'}")

    def run_check(self, deals: list[DetectedDeal], session: Session) -> None:
        """Tokenizes listing titles to perform high-speed intersection checks against a keyword blacklist, isolating non-compliant items."""
        logger.info(f"Title WatchDog gestartet mit {len(deals)} Deals")
        count_blacklisted_deals = 0
        for d in deals:
            title_words = set(d.product.title.lower().split())
            if not self.blacklist.isdisjoint(title_words):
                count_blacklisted_deals += 1
                self.repository.update_ebay_checked_value(d, ebay_checked_value=2)
                self.repository.update_sold_items_checked_value(d, sold_items_checked_value=2)
                self.repository.update_scored_checked_value(d, scored_checked_value=2)
        logger.info(f"Title WatchDog beendet. {count_blacklisted_deals} wurden geblacklistet")
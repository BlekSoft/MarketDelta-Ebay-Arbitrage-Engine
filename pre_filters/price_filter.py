from core.interfaces import Filter
from loguru import logger

from models.product_data import ProductData


class PriceFilter(Filter):
    def __init__(self, min_threshold: int, max_threshold: int) -> None:
        self.min_threshold = min_threshold
        self.max_threshold = max_threshold
        logger.debug(f"Preis Filter initialisiert mit Bereich: {self.min_threshold} {self.max_threshold} ")

    def filter_product(self, products: list[ProductData]) -> tuple[list[ProductData], int]:
        """Filters products against predefined baseline price thresholds and tracks the volume of rejected items."""
        good_deals = [p for p in products if self.min_threshold < p.price < self.max_threshold]
        return good_deals, len(products) - len(good_deals)
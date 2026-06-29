from core.interfaces import FetchData
from core.interfaces import DownloadData
from repository.db_repository import DBRepository
from loguru import logger
from sqlalchemy.orm import Session
from pre_filters.price_filter import PriceFilter

logger = logger.bind(is_scanner=True)

class EbayDataProcessingService:
    def __init__(self, download_data: DownloadData, fetch_data: FetchData, repository: DBRepository,
                 session: Session, pre_filter: PriceFilter) -> None:
        self.download_data = download_data
        self.fetch_data = fetch_data
        self.repository = repository
        self.pre_filter = pre_filter
        self.session = session
        logger.debug(f"Ebay Data Processing Service initilisert: download_data: {self.download_data} fetch_data: {self.fetch_data}"
                     f" repository: {self.repository} session: {self.session}")

    def run_check(self) -> None:
        """Streams marketplace raw data chunks to parse active listings, enforce pricing boundaries, and commit transactional sync updates to storage."""
        logger.info("Ebay Data Processing Service gestartet...")
        count_products = count_new_products = count_updatet_products = count_invalid_prices = count_filtered_products = 0
        for chunk in self.download_data.download_from_source():
            # FETCH-, FILTER- & SAVE PRODUCTS IN DATABASE
            products, chunk_invalid_prices = self.fetch_data.fetch_products(chunk)
            products, chunk_filtered_products = self.pre_filter.filter_product(products)
            chunk_new_products, chunk_updatet_products, chunk_invalid_ean = self.fetch_data.save_batch(products,
                                                                                                       self.repository)

            count_products += len(chunk)
            count_filtered_products += chunk_filtered_products
            count_new_products += chunk_new_products
            count_updatet_products += chunk_updatet_products
            count_invalid_prices += chunk_invalid_prices
        self.session.commit()
        logger.success(
            f"Ebay Data Processing Service beendet. Produkte Ingesamt: {count_products} Neue Produkte: {count_new_products}"
            f" geupdatete Produkte: {count_updatet_products} gefilterte Produkte nicht in der Preis Range: {count_filtered_products} Invalider Preis: {count_invalid_prices}")
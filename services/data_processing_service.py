from loguru import logger
from pre_filters.price_filter import PriceFilter
from config.bot_config import BotConfig

class DataProcessingService:
    def __init__(self, config: BotConfig, fetch_data_list: list, repository, download_data_list: list) -> None:
        self.config = config
        self.download_data_list = download_data_list
        self.fetch_data_list = fetch_data_list
        self.price_filter = PriceFilter(self.config.price_filter_min_price, self.config.price_filter_max_price)
        self.repository = repository
        logger.debug(f"Data Processing Service initialisiert: download_data: {self.download_data_list} fetch_data = {self.fetch_data_list}"
                     f"repository: {self.repository}")

    def run_check(self) -> None:
        """Orchestrates the core ETL pipeline by streaming raw feed chunks, parsing records, enforcing price boundaries, and committing results to storage."""
        logger.info(
            f"Data Processing Service gestartet. Einkaufsprodukte werden heruntergeladen gefetcht, gefiltert und gespeichert...")
        chunks_count = 0
        saved_products_count = 0
        products_count = 0
        count_new_products = 0
        count_updatet_products = 0
        count_invalid_ean = 0
        before_price_filter = 0
        after_price_filter = 0
        for download_data, fetch_data in zip(self.download_data_list, self.fetch_data_list):
            for chunk in download_data.download_from_source():
                chunks_count += 1
                products_count += len(chunk)

                products = fetch_data.fetch_products(chunk)

                before_price_filter += len(products)
                products, _ = self.price_filter.filter_product(products)
                after_price_filter += len(products)

                c_new_products, c_updatet_products, c_invalid_ean = fetch_data.save_batch(products, self.repository)
                saved_products_count += (c_new_products + c_updatet_products)
                count_new_products += c_new_products
                count_updatet_products += c_updatet_products
                count_invalid_ean += c_invalid_ean

        logger.success(
            f"Data Processing Service beendet. Durchläufe: {chunks_count} Produkte: Insgesamt: {products_count}"
            f" neu: {count_new_products} geupdatet: {count_updatet_products} mit invalider ean: {count_invalid_ean}"
            f" Produkte nicht in der Price Range: {before_price_filter - after_price_filter} Gespeichert: {saved_products_count}")
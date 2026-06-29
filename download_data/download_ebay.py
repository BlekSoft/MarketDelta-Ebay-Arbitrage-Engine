from apis.offical_ebay_api import OfficialEbayAPI
from core.interfaces import DownloadData
from loguru import logger
from typing import Iterator
from config.ebay_scanner_config import EbayScannerConfig

logger = logger.bind(is_scanner=True)

class DownloadEbay(DownloadData):
    def __init__(self, product_groups: list[str], chunk_size: int, ebay_api: OfficialEbayAPI,
                 config: EbayScannerConfig) -> None:
        self.product_groups = product_groups
        self.ebay_api = ebay_api
        self.chunk_size = chunk_size
        self.config = config
        logger.debug((f"DownloadEbay initalisiert mit: Länge Produkt Gruppen: {len(product_groups)} Ebay API: {ebay_api}"
                      f" Chunk Size: {self.chunk_size}"))

    def download_from_source(self) -> Iterator[list[dict]]:
        logger.info("Download mit offieller eBay API gestartet...")
        buffer = []
        product_count = 0
        for p in self.product_groups:
            responses_list = self.ebay_api.fetch_products(p, api_limit=self.config.api_limit, account_type=self.config.api_account_type)
            for response in responses_list:
                if "itemSummaries" in response:
                    chunk = response.get('itemSummaries', [])
                else:
                    continue
                product_count += len(chunk)
                buffer.extend(chunk)
                while len(buffer) >= self.chunk_size:
                    chunk_to_send = buffer[:self.chunk_size]
                    buffer = buffer[self.chunk_size:]
                    yield chunk_to_send
        if buffer:
            yield buffer
        logger.success(f"Download beendet. Heruntergeladene Produkte: {product_count}")


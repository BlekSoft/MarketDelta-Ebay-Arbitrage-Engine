from database.db_models import DetectedDeal
from models.tables_model import TABLES_EBAY, TABLES_EBAY_BWARE
from models.ebay_ean import EbayEan
from loguru import logger
from repository.db_repository import DBRepository
from apis.offical_ebay_api import OfficialEbayAPI


class EanResolutionService:
    def __init__(self, repository: DBRepository, api: OfficialEbayAPI) -> None:
        self.repository = repository
        self.api = api
        logger.debug(f"Ean Resolution Serivce initalisiert: Repository: {self.repository} Api: {self.api}")

    def run_check(self, deals: list[DetectedDeal]) -> None:
        """Queries external API layers to resolve standard GTIN/EAN barcodes for active marketplace listings and routes them to their respective storage tables."""
        valid_deals = [d for d in deals if d.product_ebay_id or d.product_ebay_bware_id]
        logger.info(f"Ean Resolution Service gestartet für {len(deals)} Deals...")
        ean_list = []
        count_eans = 0
        for d in valid_deals:
            result = self.api.fetch_item(d.product.item_id)
            ean = result.get('gtin')
            count_eans += 1 if ean else 0
            if d.product_ebay_id:
                ean_entry = EbayEan(
                    ean=ean,
                    table=TABLES_EBAY,
                    id=d.product_ebay_id
                )
                ean_list.append(ean_entry)
            if d.product_ebay_bware_id:
                ean_entry = EbayEan(
                    ean=ean,
                    table=TABLES_EBAY_BWARE,
                    id=d.product_ebay_bware_id
                )
                ean_list.append(ean_entry)
        logger.success(f"Ean Resolution Service beedent. Gefundene Eans: {count_eans}")
        self.repository.save_ebay_ean(ean_list)
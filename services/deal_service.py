from core.interfaces import Service
from loguru import logger
from database.db_models import ProductEbay, ProductEbayBWare, Product
from models.tables_model import TABLES_SUPPLIER, TABLES_EBAY, TABLES_EBAY_BWARE
from repository.db_repository import DBRepository
from sqlalchemy.orm import Session


class DealService(Service):
    def __init__(self, repository: DBRepository) -> None:
        self.repository = repository

    def run_check(self, deals: list[Product | ProductEbay | ProductEbayBWare], session: Session) -> None:
        """Resolves polymorphic product instances against dynamic database targets to persist completely new deal records or update existing tracking parameters."""
        logger.info(f"Deal speicher Service gestartet. Zu speichernde Deals: {len(deals)}")
        table_map = {Product: TABLES_SUPPLIER,
                     ProductEbay: TABLES_EBAY,
                     ProductEbayBWare: TABLES_EBAY_BWARE}

        not_existing_deal_count = 0
        for d in deals:
            tables = table_map.get(type(d))
            if tables is None:
                logger.error(f"Error: Tabelle für {type(d)} exisitert nicht in table_map")
                continue
            existing_deal = self.repository.get_deal_by_product_id(d.id, tables)
            avg_price = self.repository.get_deal_avg_price(d.id, tables)
            if existing_deal is None:
                not_existing_deal_count += 1
                existing_deal = self.repository.save_new_deal(d.id, avg_price, tables)
            self.repository.update_new_deal(d.total_price, existing_deal, avg_price)
        logger.success(
            f"Deal speicher Service beendet. Neue Einkaufsdeals: {not_existing_deal_count} Einkaufsdeals geupdatet: {len(deals) - not_existing_deal_count}")
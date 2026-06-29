from dataclasses import dataclass
from database.db_models import ProductEbay, ProductEbayBWare, PriceHistoryEbay, PriceHistoryEbayBWare, DetectedDeal
from database.db_models import Product, PriceHistory
from typing import Type, Any


@dataclass
class TableModel:
    table: Type[ProductEbay] | Type[ProductEbayBWare] | Type[Product]
    table_history: Type[PriceHistoryEbay] | Type[PriceHistoryEbayBWare] | Type[PriceHistory]
    product_id: str
    relations_attr: Any

TABLES_SUPPLIER = TableModel(table=Product, table_history=PriceHistory, product_id="product_id", relations_attr=DetectedDeal.product_supplier)
TABLES_EBAY = TableModel(table=ProductEbay, table_history=PriceHistoryEbay, product_id="product_ebay_id", relations_attr=DetectedDeal.product_ebay)
TABLES_EBAY_BWARE = TableModel(table=ProductEbayBWare, table_history=PriceHistoryEbayBWare, product_id="product_ebay_bware_id", relations_attr=DetectedDeal.product_ebay_bware)


ALL_MARKETS = [TABLES_SUPPLIER, TABLES_EBAY, TABLES_EBAY_BWARE]


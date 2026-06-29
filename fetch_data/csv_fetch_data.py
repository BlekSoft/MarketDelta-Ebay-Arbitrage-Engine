from core.interfaces import FetchData
from models.product_data import ProductData
import pandas as pd
from repository.db_repository import DBRepository

class CSVfetchData(FetchData):
    def fetch_products(self, raw_data: pd.DataFrame) -> list[ProductData]:
        """Maps data rows from a raw tabular input feed into structured, validated ProductData data objects."""
        products = []
        if raw_data is not None:
            for index, row in raw_data.iterrows():
                total_price = self.get_total_price(row)

                p = ProductData(
                    product_index=int(str(index)),
                    ean=row['ean'],
                    url=row['aw_deep_link'],
                    title=row['product_name'],
                    price=row['display_price'],
                    uvp=row['rrp_price'],
                    old_price=row['product_price_old'],
                    merchant=row['merchant_name'],
                    delivery_cost=row['delivery_cost'],
                    brand=row['brand_name'],
                    total_price=total_price
                )
                products.append(p)
        return products

    @staticmethod
    def get_total_price(row: pd.Series) -> float:
        """Calculates final combined price states by stacking delivery costs on top of baseline display values."""
        if row['delivery_cost'] is None or row['delivery_cost'] <= 0:
            return row['display_price']
        return row['display_price'] + row['delivery_cost']

    @staticmethod
    def save_batch(batch: list[ProductData], repository: DBRepository) -> tuple[int, int, int]:
        """Persists collection chunks into the database repository and tracks modification metric counters."""
        if batch is None or len(batch) == 0:
            return 0, 0, 0
        count_new_products, count_updatet_products, count_invalid_ean = repository.save_product_supplier(batch)
        return count_new_products, count_updatet_products, count_invalid_ean




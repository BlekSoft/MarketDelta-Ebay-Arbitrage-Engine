from core.interfaces import FetchData
from models.product_data import ProductData
from repository.db_repository import DBRepository


class EbayFetchData(FetchData):
    def __init__(self) -> None:
        pass

    def fetch_products(self, items: list[dict]) -> tuple[list[ProductData], int]:
        """Parses raw payload listings from the official eBay Browse API into validated ProductData objects while tracking malformed pricing entries."""
        if not items:
            return [], 0

        ebay_products = []
        count_invalid_prices = 0
        for item in items:
            # EXTRACT PRICES
            price = item.get('price', {}).get('value')
            delivery_cost = None
            shipping_options = item.get('shippingOptions', [])
            if shipping_options:
                delivery_cost = shipping_options[0].get('shippingCost', {}).get('value')
            if price and delivery_cost:
                price = float(price)
                delivery_cost = float(delivery_cost)
                total_price = price + delivery_cost
            else:
                count_invalid_prices += 1
                continue

            p = ProductData(
                epid=item.get('epid'),
                url=item.get('itemWebUrl'),
                item_id=item.get('itemId'),
                price=price,
                delivery_cost=delivery_cost,
                currency=item.get('price', {}).get('currency'),
                title=item.get('title'),
                condition=item.get('condition'),
                category_id=item.get('categories', [{}])[0].get('categoryId'),
                category_name=item.get('categories', [{}])[0].get('categoryName'),
                total_price=total_price
            )

            ebay_products.append(p)

        return ebay_products, count_invalid_prices

    @staticmethod
    def save_batch(batch: list[ProductData], repository: DBRepository) -> tuple[int, int, int]:
        """Commits extracted eBay product structures to the persistent storage tier and exposes delta status telemetry flags."""
        if not batch:
            return 0, 0, 0
        count_new_products, count_updatet_products, count_invalid_ean = repository.save_product_ebay(batch)
        return count_new_products, count_updatet_products, count_invalid_ean



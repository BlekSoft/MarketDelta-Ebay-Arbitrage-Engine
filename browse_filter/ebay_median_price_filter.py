from collections import Counter
from dotenv import load_dotenv
from database.db_models import DetectedDeal
from models.ebay_comparison import EbayComparison
from models.ebay_search_request import EbaySearchRequest
from models.ebay_price_result import EbayPriceResult
from utils.check_title_match import check_title_match
from core.interfaces import Filter
from loguru import logger
import statistics
from pathlib import Path
from apis.offical_ebay_api import OfficialEbayAPI

base_dir = Path(__file__).resolve().parent
path = base_dir / ".env"
load_dotenv(path)

class EbayMedianPriceFilter(Filter):
    """
        A service class to identify the lowest market price for specific products on eBay Germany.

        This class automates the entire verification pipeline:
        1. Authenticates via eBay OAuth (Client Credentials Grant).
        2. Fetches live listings using EAN-based queries via the Browse API.
        3. Validates results using fuzzy string matching to ensure product relevance.
        4. Filters for specific criteria such as item condition and seller types.
        5. Calculates the minimum total price (including shipping) among valid listings."""

    def __init__(self, ebay_api: OfficialEbayAPI) -> None:
        self.ebay_api = ebay_api

    def filter_product(self, products: list[DetectedDeal]) -> list[EbayPriceResult]:
        """Orchestrates the filtering process by querying active eBay listings to evaluate prices, conditions, and marketplace metadata."""
        logger.info(f"Ebay Median Price Filter gestartet. Zu verarbeitende Produkte: {len(products)} ")
        ebay_search_parameters = self.fetch_ebay_search_parameters(products)
        ebay_search_results = []
        for p in ebay_search_parameters:
            # API REQUEST
            response = self.ebay_api.fetch_products(keyword=p.keyword)
            if not response:
                continue
            ebay_products = self.build_ebay_products(response, p.keyword)
            if not ebay_products:
                logger.debug(f"Keine Einträge auf eBay gefunden für: {p.title}")
                continue

            # FILTER TITLE & CONDITION
            ebay_products = self.score_title(ebay_products, p.title)
            ebay_products = self.filter_title(ebay_products)
            ebay_products = self.filter_condition(ebay_products)
            if not ebay_products:
                logger.debug(
                    f"ebay_products ist nach title_filter, check_score, is_valid_condition leer für Produkt: {p.title}")
                continue

            # CALCULATE MEDIAN PRICE, EBAY CATEGORY ID + NAME, SEARCH TITLE FÜR SOLD ITEMS API & ACTIVE EBAY LISTINGS
            median_price = self.get_median_price(ebay_products)
            category_id, category_name = self.get_ebay_category(ebay_products)
            search_title = self.get_search_title(ebay_products)
            active_ebay_listings = self.get_active_ebay_listings(ebay_products)

            search_result = self.build_result_container(product_id=p.product_id, median_price=median_price,
                                                        category_id=category_id,
                                                        category_name=category_name,
                                                        active_ebay_listings=active_ebay_listings,
                                                        ebay_search_title=search_title)
            ebay_search_results.append(search_result)
        logger.success(f"Ebay Median Price Filter beendet. Gefundene Produkte: {len(ebay_search_results)}")
        return ebay_search_results

    @staticmethod
    def score_title(ebay_products: list[EbayComparison], input_title: str) -> list[EbayComparison]:
        """Calculates and assigns a matching score to each product based on the input title."""
        for p in ebay_products:
            score = check_title_match(input_title, p.title)
            p.score = score
        return ebay_products

    @staticmethod
    def filter_title(ebay_products: list[EbayComparison]) -> list[EbayComparison]:
        """Filters the product list to retain only items with a matching score of 40 or higher."""
        clean_ebay_products = [p for p in ebay_products if p.score >= 40]
        return clean_ebay_products

    @staticmethod
    def get_median_price(ebay_products: list[EbayComparison]) -> float | None:
        """Extracts all total prices and returns the median value to eliminate outliers."""
        prices = [p.total_price for p in ebay_products]
        if not prices:
            return None
        return statistics.median(prices)

    @staticmethod
    def filter_condition(ebay_products: list[EbayComparison]) -> list[EbayComparison]:
        """Filters the product list to include only items with a 'New' condition status."""
        ebay_products_valid_c = [p for p in ebay_products if p.condition == "Neu"]
        return ebay_products_valid_c

    @staticmethod
    def fetch_ebay_search_parameters(products: list[DetectedDeal]) -> list[EbaySearchRequest]:
        """Extracts EAN identifiers or fallback titles from detected deals to construct formatted eBay search payloads."""
        ebay_search_parameters = []

        for p in products:
            ean = getattr(p.product, "ean", None)
            if ean:
                keyword = str(ean).split(".")[0].strip()
            else:
                keyword = p.product.title
            product = EbaySearchRequest(
                keyword=keyword,
                title=p.product.title,
                product_id=p.id
            )
            ebay_search_parameters.append(product)
        return ebay_search_parameters

    @staticmethod
    def build_result_container(product_id: str, median_price: float, category_id: str, category_name: str,
                               active_ebay_listings: int, ebay_search_title: str) -> EbayPriceResult:
        """Wraps evaluated marketplace data and indexing fields into a structured EbayPriceResult data container."""
        return EbayPriceResult(
            product_id=product_id,
            ebay_median_price=median_price,
            ebay_category_id=category_id,
            ebay_category_name=category_name,
            active_ebay_listings=active_ebay_listings,
            ebay_search_title=ebay_search_title
        )

    @staticmethod
    def get_ebay_category(ebay_products: list[EbayComparison]) -> tuple[str, str] | tuple[None, None]:
        """Extracts the eBay category identifier and marketplace name from the most recent valid listing item."""
        if not ebay_products:
            return None, None

        last_p = ebay_products[-1]

        cat_id = getattr(last_p, 'category_id', None)
        cat_name = getattr(last_p, 'category_name', None)

        if cat_id and cat_name:
            return cat_id, cat_name

        return None, None

    @staticmethod
    def get_search_title(ebay_products: list[EbayComparison]) -> str:
        """Aggregates item descriptions to extract and return the top 5 most common words as a space-separated string."""
        all_words = []
        for p in ebay_products:
            title_list = p.title.lower().split()
            all_words.extend(title_list)

        top_words = Counter(all_words).most_common(5)
        top_words = [w[0] for w in top_words]
        top_words = " ".join(top_words)
        return top_words

    @staticmethod
    def get_active_ebay_listings(ebay_products: list[EbayComparison]) -> int | None:
        """Returns the total volume count of currently active and valid marketplace items matching the criteria."""
        if not ebay_products:
            return None
        return len(ebay_products)

    @staticmethod
    def build_ebay_products(responses_list: list[dict], keyword: str) -> list[EbayComparison]:
        """Parses raw JSON payload data packages into collections of structured EbayComparison marketplace models."""
        ebay_products = []
        for response in responses_list:
            if "itemSummaries" in response:
                items = response.get('itemSummaries')
                for item in items:
                    price = item.get('price', {}).get('value')
                    price = float(price) if price else None
                    delivery_cost = item.get('shippingOptions', [{}])[0].get('shippingCost', {}).get('value')
                    delivery_cost = float(delivery_cost) if delivery_cost else 0.0
                    currency = item.get('price', {}).get('currency')
                    title = item.get('title')
                    condition = item.get('condition')
                    category = item.get('categories', [{}])[0]
                    category_id = category.get('categoryId')
                    category_name = category.get('categoryName')
                    if price and delivery_cost:
                        total_price = price + delivery_cost
                    elif price:
                        total_price = price
                    else:
                        total_price = None

                    product = EbayComparison(
                        keyword=keyword,
                        price=price,
                        currency=currency,
                        title=title,
                        delivery_cost=delivery_cost,
                        total_price=total_price,
                        condition=condition,
                        category_id=category_id,
                        category_name=category_name,
                    )
                    ebay_products.append(product)
        return ebay_products


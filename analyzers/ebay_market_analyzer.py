import requests
from dotenv import load_dotenv, find_dotenv
from datetime import datetime, timedelta
from database.db_models import DetectedDeal
from repository.db_repository import DBRepository
from utils.json_utils import save_json, dict_to_json_load
from models.ebay_sold_items import EbaySoldItems
from models.ebay_market_research import EbayMarketResearch
import statistics
from loguru import logger
from utils.wait_until_next_day import wait_until_next_day
from utils.check_title_match import check_title_match
import os
from sqlalchemy.orm import Session

load_dotenv(find_dotenv())

class EbayMarketAnalyzer:
    def __init__(self, daily_api_limit: int, max_age_days: int, repository: DBRepository, session: Session) -> None:
        self.api_url = "https://ebay-average-selling-price.p.rapidapi.com/findCompletedItems"
        self.api_key = os.getenv("RAPID_API_SOLD_ITEMS_KEY")
        self.api_counter_json_name = "rapid_api_sold_items_counter"
        self.api_daily_limit = daily_api_limit
        self.max_age_days = max_age_days
        self.repository = repository
        self.session = session

    def analyze_product(self, products: list[DetectedDeal]) -> list[EbayMarketResearch]:
        """Orchestrates the market research workflow for a list of detected deals by gathering and filtering eBay sold items data."""
        market_research_results = []
        for p in products:
            keyword = p.product.title
            if p.product.ean and p.product.ean.isdigit():
                keyword = p.product.ean

            response = self.fetch_products(keyword=keyword, category_id=p.ebay_category_id)

            results = response.get('results', 0) if response else 0
            self.repository.save_deals_sold_items_history(p, keyword, results)
            self.session.commit()
            logger.debug(f"sold_items_api Results: {results} mit Keyword: {keyword}")

            sold_products = self.build_sold_products(response)

            if sold_products is None:
                market_research_result = EbayMarketResearch(
                    title=p.product.title, sell_through_rate=None, stability=None, velocity=0,
                    competition=0, median_sale_price=None, sample_size=0, days_to_sell=999,
                    potential_profit=None, product_id=0, created_at=datetime.now()
                )
                market_research_results.append(market_research_result)
                continue

            sold_products = self.filter_condition(sold_products)
            logger.debug(f"sold_items_api nach filter_condition Länge sold_products: {len(sold_products)}")
            sold_products = self.filter_sold_date(sold_products, self.max_age_days)
            logger.debug(f"sold_items_api nach filter_sold_date Länge sold_products: {len(sold_products)}")

            sold_products = self.score_title(sold_products, p.product.title)
            sold_products = self.filter_title(sold_products)
            logger.debug(f"sold_items_api nach filter_title Länge sold_products: {len(sold_products)}")

            active_ebay_listings = self.get_active_listings(p)

            median_sale_price = self.get_median_sale_price(sold_products)
            sample_size = self.get_sample_size(sold_products)

            market_research_result = EbayMarketResearch(
                title=p.product.title,
                velocity=len(sold_products),
                competition=self.get_competition(sold_products),
                median_sale_price=median_sale_price,
                stability=self.get_stability(sold_products, median_sale_price),
                sample_size=sample_size,
                days_to_sell=self.get_days_to_sell(active_ebay_listings, sample_size),
                potential_profit=self.get_potential_profit(p, median_sale_price),
                sell_through_rate=min(100,
                                      (len(sold_products) / active_ebay_listings) * 100 if active_ebay_listings not in (
                                          None, 0) else 0),
                product_id=p.id,
                created_at=datetime.now()
            )
            market_research_results.append(market_research_result)
        return market_research_results

    def fetch_products(self, keyword: str, category_id: str | None = None) -> dict | None:
        """Executes a POST request against the eBay average selling price endpoint while handling API daily limits."""
        payload = {
            "keywords": keyword,
            "max_search_results": "240",
            "remove_outliers": "true",
            "site_id": "77"
        }
        logger.debug(f"sold_api Search Keyword: {keyword}")

        if category_id is not None:
            payload['category_id'] = category_id
            logger.debug(f"sold_api Titel Suche mit Keyword: {keyword} Category ID: {category_id}")

        headers = {
            "x-rapidapi-key": self.api_key,
            "x-rapidapi-host": "ebay-average-selling-price.p.rapidapi.com",
            "Content-Type": "application/json"
        }

        while self.get_api_counter(self.get_date()) >= self.api_daily_limit:
            logger.warning("API LIMIT erreicht. Warte bis zum nächsten Tag.")
            wait_until_next_day()
        try:
            response = requests.post(self.api_url, json=payload, headers=headers)
            self.set_api_counter(self.get_date())
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            logger.error(f"Fehler beim Abrufen in der sold_item_api: {e}")
            return None

    def set_api_counter(self, date: str) -> None:
        """Increments the local persistent JSON file counter for tracking daily API usage requests."""
        counter_dict = dict_to_json_load(self.api_counter_json_name)

        entry = counter_dict.get(date)
        if not entry:
            counter_dict[date] = 1
        else:
            counter_dict[date] += 1

        save_json(self.api_counter_json_name, counter_dict)

    def get_api_counter(self, date: str) -> int:
        """Retrieves the total number of executed API requests for a specific calendar date from local cache."""
        counter_dict = dict_to_json_load(self.api_counter_json_name)
        return counter_dict.get(date, 0)

    def build_sold_products(self, response: dict | None) -> list[EbaySoldItems] | None:
        """Parses raw JSON dictionary responses into a collection of validated EbaySoldItems model instances."""
        products = response.get('products') if response else None
        sold_products = []
        if not products:
            logger.error(f"{response} ist fehlerhaft")
            return None

        for p in products:
            title = p.get('title')
            sale_price = p.get('sale_price')
            shipping_price = p.get('shipping_price')
            condition = p.get('condition')
            buying_format = p.get('buying_format')
            date_sold = p.get('date_sold')
            currency = p.get('currency')
            item_id = p.get('item_id')

            date_sold_datetime = self.parse_date(date_sold)
            total_price = sale_price + (shipping_price or 0)

            sold_product = EbaySoldItems(
                title=title, sale_price=sale_price, delivery_cost=shipping_price,
                total_price=total_price, currency=currency, condition=condition,
                date_sold=date_sold_datetime, buying_format=buying_format, item_id=item_id
            )
            sold_products.append(sold_product)
        return sold_products

    @staticmethod
    def filter_condition(sold_products: list[EbaySoldItems]) -> list[EbaySoldItems]:
        """Filters data streams to only preserve products matching the official 'Neu |' condition state."""
        return [p for p in sold_products if p.condition == 'Neu |']

    @staticmethod
    def filter_sold_date(sold_products: list[EbaySoldItems], max_age_days: int) -> list[EbaySoldItems]:
        """Excludes historical market items that were sold older than the allowed max age threshold days."""
        date = datetime.now()
        delta = date - timedelta(days=max_age_days)
        return [p for p in sold_products if delta < p.date_sold]

    @staticmethod
    def parse_date(date_str: str) -> datetime | None:
        """Converts localized German raw eBay string representations ('Verkauft 12. Jan. 2026') into structured datetime entries."""
        if not date_str:
            return None
        month_map = {
            "Jan": 1, "Feb": 2, "Mrz": 3, "Apr": 4,
            "Mai": 5, "Jun": 6, "Jul": 7, "Aug": 8,
            "Sep": 9, "Okt": 10, "Nov": 11, "Dez": 12
        }

        day, month, year = date_str.replace('Verkauft', '').replace('.', '').split()
        return datetime(int(year), int(month_map[month]), int(day))

    @staticmethod
    def get_active_listings(p: DetectedDeal) -> int:
        """Extracts the count of concurrent active marketplace listings stored within the current deal payload."""
        return p.active_ebay_listings

    @staticmethod
    def get_stability(sold_products: list[EbaySoldItems], median_sale_price: float | None) -> float | None:
        """Calculates price index stability percentage based on absolute mean deviation from market median."""
        prices = [s.total_price for s in sold_products]
        if not prices or not median_sale_price or median_sale_price <= 0:
            return None

        total_deviation_pct = 0
        for price in prices:
            deviation_pct = abs(((price - median_sale_price) / median_sale_price) * 100)
            total_deviation_pct += deviation_pct

        avg_deviation_pct = (total_deviation_pct / len(prices))
        stability = 100 - avg_deviation_pct
        return round(max(0.0, stability), 2)

    @staticmethod
    def get_competition(sold_products: list[EbaySoldItems]) -> int | None:
        """Counts the number of unique competitor listings by isolating unique item identifier strings."""
        if not sold_products:
            return None
        return len({s.item_id for s in sold_products if s.item_id})

    @staticmethod
    def get_median_sale_price(sold_products: list[EbaySoldItems]) -> float | None:
        """Computes the mathematical median price value from historical aggregated secondary market items."""
        prices = [s.total_price for s in sold_products]
        if not prices:
            return None
        return statistics.median(prices)

    @staticmethod
    def get_sample_size(sold_products: list[EbaySoldItems]) -> int | None:
        """Returns the total volume size of successfully fetched and verified historical marketplace transactions."""
        if not sold_products:
            return None
        return len(sold_products)

    def get_days_to_sell(self, active_listings: int, sample_size: int) -> int | None:
        """Estimates localized liquid turn rate velocities mapping listing depth against absolute target sample scopes."""
        if not sample_size or sample_size == 0:
            return None
        return round((active_listings / sample_size) * self.max_age_days)

    @staticmethod
    def get_potential_profit(p: DetectedDeal, median_sale_price: float | None) -> float | None:
        """Computes basic margin spread deltas between target purchase costs and predicted median pricing states."""
        if median_sale_price is None or p.detected_price is None:
            return None
        return median_sale_price - p.detected_price

    @staticmethod
    def get_date() -> str:
        """Generates standard calendar date strings formatted to ISO standard 8601 layout structure."""
        return datetime.now().date().strftime("%Y-%m-%d")

    @staticmethod
    def score_title(sold_products: list[EbaySoldItems], base_title: str) -> list[EbaySoldItems]:
        """Evaluates semantic similarity scores matching product descriptions against a benchmark string profile."""
        for s in sold_products:
            score = check_title_match(s.title, base_title)
            s.score = score
        return sold_products

    @staticmethod
    def filter_title(sold_products: list[EbaySoldItems]) -> list[EbaySoldItems]:
        """Excludes historical entries falling short of established semantic classification matching thresholds."""
        return [s for s in sold_products if s.score >= 45]

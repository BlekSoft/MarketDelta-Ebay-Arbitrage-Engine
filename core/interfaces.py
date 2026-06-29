from typing import Iterator, Any
from database.db_models import DetectedDeal, Product, ProductEbay, ProductEbayBWare
from models.deal_scores import DealScores
from models.product_data import ProductData
from urllib.parse import urlparse, parse_qs, urlencode
from repository.db_repository import DBRepository
from sqlalchemy.orm import Session


class FetchData:
    def fetch_products(self, raw_data: list[dict]) -> list[ProductData]:
        raise NotImplementedError

    @staticmethod
    def save_batch(products: list, repository: DBRepository) -> tuple[int, int, int]:
        raise NotImplementedError

class DownloadData:
    def download_from_source(self) -> Iterator[Any]:
        raise NotImplementedError

class Filter:
    def filter_product(self, products: list[Any]) -> list[Any] | tuple[list[Any], int]:
        raise NotImplementedError

class Scorer:
    def score_product(self, products: list[DetectedDeal]) -> list[DealScores]:
        raise NotImplementedError

class Detector:
    def product_detector(self) -> list[Product | ProductEbay | ProductEbayBWare]:
        raise NotImplementedError

class Service:
    def run_check(self, deals: list[DetectedDeal], session: Session) -> None:
        raise NotImplementedError

class API:
    def fetch_products(self, keyword: str) -> list[dict]:
        raise NotImplementedError

class WatchDog:
    def run_check(self, processed_ebay_deals: list[DetectedDeal], session: Session) -> None:
        raise NotImplementedError

class UserNotifier:
    def __init__(self):
        pass

    def notifier_user(self, message_list: list[str]) -> None:
        raise NotImplementedError

    def clean_url(self, url: str) -> str:
        u = urlparse(url)
        query = parse_qs(u.query)
        query.pop('a', None)
        cleaned_url = u._replace(query=urlencode(query, doseq=True)).geturl()
        return cleaned_url


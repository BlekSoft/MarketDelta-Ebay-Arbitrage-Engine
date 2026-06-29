import pytest
from unittest.mock import MagicMock
from services.data_processing_service import DataProcessingService
from collections import namedtuple

def test_fetch_data_service():
    raw_data = ["x"] * 300
    FakeProduct = namedtuple('FakeProduct',['price'])
    fake_products = [FakeProduct(price=30), FakeProduct(price=70), FakeProduct(price=220)]

    FakeConfig = namedtuple('FakeConfig',['price_filter_min_price', 'price_filter_max_price'])
    config = FakeConfig(price_filter_min_price=50, price_filter_max_price=200)
    repository = MagicMock()
    fetch_data = MagicMock()
    download_data = MagicMock()

    fetch_data.fetch_products.return_value = fake_products
    download_data.download_from_source.return_value = raw_data
    repository.save_product.return_value = 1, 2, 3

    service = DataProcessingService(config, fetch_data, repository, download_data)

    service.run_check()

    saved = repository.save_product.call_args[0][0]

    assert [p.price for p in saved] == [70]
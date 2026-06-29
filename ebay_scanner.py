from database.db_setup import create_session
from services.ebay_data_processing_service import EbayDataProcessingService
from download_data.download_ebay import DownloadEbay
from fetch_data.ebay_fetch_data import EbayFetchData
from repository.db_repository import DBRepository
from apis.offical_ebay_api import OfficialEbayAPI
from pre_filters.price_filter import PriceFilter
from database.db_setup import init_db
from log.logger import start_logger
from utils.api_limiter import ApiLimiter
from config.ebay_scanner_config import EbayScannerConfig
from ebay_scanner_utils.product_keyword_list import super_product_list

session = create_session()

config = EbayScannerConfig(
    api_limit=4000,
    product_groups=super_product_list,
    price_filter_min_price=40,
    price_filter_max_price=200,
    download_chunk_size=500,
    api_account_type="BUSINESS, INDIVIDUAL"
)

repository = DBRepository(session)
fetch_data = EbayFetchData()
api_limiter = ApiLimiter()
api = OfficialEbayAPI(api_limiter)
pre_filter = PriceFilter(min_threshold=config.price_filter_min_price, max_threshold=config.price_filter_max_price)
download_data = DownloadEbay(chunk_size=500, ebay_api=api, product_groups=config.product_groups, config=config)
service = EbayDataProcessingService(repository=repository, fetch_data=fetch_data, download_data=download_data, session=session, pre_filter=pre_filter)

def main():
    init_db()
    start_logger()
    service.run_check()


if __name__ == "__main__":
    main()

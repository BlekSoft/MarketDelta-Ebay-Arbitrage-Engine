from dataclasses import dataclass

@dataclass
class EbayScannerConfig:
    price_filter_min_price: int
    price_filter_max_price: int
    download_chunk_size: int
    product_groups: list
    api_limit: int
    api_account_type: str

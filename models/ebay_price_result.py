from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

@dataclass(frozen=True)
class EbayPriceResult:
    product_id: str
    ebay_median_price: Optional[float]
    ebay_category_id: Optional[str]
    ebay_category_name: Optional[str]
    active_ebay_listings: Optional[int]
    ebay_search_title: Optional[str]
    processed_at: datetime = field(default_factory=datetime.now)
from dataclasses import dataclass
from typing import Optional, Any

@dataclass
class ProductData:
    title: Optional[str]
    price: Optional[float]
    url: Optional[str] = None
    old_price: Optional[Any] = None
    uvp: Optional[Any] = None
    merchant: Optional[str] = None
    delivery_cost: Optional[float] = None
    brand: Optional[str] = None
    total_price: Optional[float] = None
    product_index: Optional[int] = None
    currency: Optional[str] = None
    condition: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    item_id: Optional[str] = None

    ean: Optional[str] = None
    epid: Optional[str] = None
    avg_shop_price: Optional[float] = None
    ebay_sold_avg: Optional[float] = None
    profit: Optional[float] = None
    roi: Optional[float] = None
    score: Optional[float] = None
from dataclasses import dataclass
from typing import Optional

@dataclass
class EbayComparison:
    title: str
    price: float
    delivery_cost: float
    total_price: float
    currency: str
    condition: str
    category_id: str
    category_name: str
    keyword: Optional[str] = None
    ean: Optional[str] = None

    score: Optional[float] = 0.0





from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

@dataclass
class EbaySoldItems:
    title: str
    sale_price: float
    delivery_cost: float
    total_price: Optional[float]
    currency: str
    condition: str
    item_id: int
    date_sold: Optional[datetime]
    buying_format: str
    processed_at: datetime = field(default_factory=datetime.now)

    category_id: Optional[str] = None
    ean: Optional[str] = None
    score: Optional[float] = 0.0
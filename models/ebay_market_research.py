from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class EbayMarketResearch:
    title: str
    median_sale_price: Optional[float]
    product_id: int
    sell_through_rate: Optional[float]
    stability: Optional[float]
    velocity: int
    sample_size: int
    competition: int
    days_to_sell: int
    potential_profit: Optional[float]

    created_at: field(default_factory=datetime.now)
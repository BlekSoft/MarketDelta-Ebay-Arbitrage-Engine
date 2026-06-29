from dataclasses import dataclass
from typing import Optional

@dataclass
class EbaySearchRequest:
    title: str
    product_id: str
    ean: Optional[str] = None
    keyword: Optional[str] = None

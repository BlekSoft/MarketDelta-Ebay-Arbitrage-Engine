from dataclasses import dataclass
from models.tables_model import TableModel

@dataclass
class EbayEan:
    ean: str
    id: int
    table: TableModel
from datetime import timedelta, datetime
from loguru import logger
from models.tables_model import ALL_MARKETS
from sqlalchemy import func, select
from core.interfaces import Detector
from models.tables_model import TableModel
from database.db_models import Product, ProductEbay, ProductEbayBWare
from sqlalchemy.orm import Session
from typing import cast


class HistoryDeltaDetectorAVGPrice(Detector):
    def __init__(self, price_pct_drop: int, time_window_days: int, session: Session) -> None:
        self.session = session
        self.price_factor = 1 - (price_pct_drop / 100)
        self.cut_off_date = (datetime.now() - timedelta(days=time_window_days))
        logger.debug(f"History Delta Detector AVG Price initialisiert mit: Price Factor: {self.price_factor}"
                     f" Time Limit Tage: {time_window_days}")

    def product_detector(self) -> list[Product | ProductEbay | ProductEbayBWare]:
        """Iterates through all configured marketplace tables to aggregate detected buying opportunities."""
        all_deals = []
        for tables in ALL_MARKETS:
            deals = self._execute_detector(tables)
            all_deals.extend(deals)

        return all_deals

    def _execute_detector(self, tables: TableModel) -> list[Product | ProductEbay | ProductEbayBWare]:
        """Executes a subquery comparison matching current prices against a rolling historical average to flag deep discounts."""
        logger.info(f"History Delta Detector AVG Price gestartet für: {tables.table.__name__}.")
        avg_price_subquery = (
            select(
                tables.table.id.label("product_id"),
                func.avg(tables.table_history.price).label("avg_price")
            )
            .select_from(tables.table)
            .join(tables.table_history, tables.table.id == tables.table_history.product_id)
            .where(tables.table_history.timestamp >= self.cut_off_date)
            .group_by(tables.table.id)
            .subquery()
        )

        stmt = (
            select(tables.table)
            .join(avg_price_subquery, tables.table.id == avg_price_subquery.c.product_id)
            .where(tables.table.price <= avg_price_subquery.c.avg_price * self.price_factor,
                   tables.table.is_active == True)
        )

        raw_deals = self.session.execute(stmt).scalars().all()
        return_types = list[Product | ProductEbay | ProductEbayBWare]
        deals = cast(return_types, raw_deals)
        logger.success(f"History Delta Detector AVG Price beendet. Gefunde Einkaufsdeals: {len(deals)}")
        return deals

from loguru import logger

from models.deal_scores import DealScores


class DecisionMaker:
    def __init__(self) -> None:
        pass

    @staticmethod
    def run_check(scored_deals: list[DealScores]) -> list[DealScores]:
        """Filters scored deals against strict confidence, profit, and overall score thresholds to isolate high-quality opportunities."""
        logger.info(f"Decision Maker gestartet mit {len(scored_deals)} zu bewertenden Deals.")
        scored_count = 0
        good_deals = []
        for s in scored_deals:
            if s.score_confidence < 40:
                continue

            if s.score_profit < 50:
                continue

            if s.score_overall < 60:
                continue
            good_deals.append(s)
            scored_count += 1
        logger.success(f"Decision Maker beendet. {scored_count} Deals wurden durchgelassen.")
        return good_deals
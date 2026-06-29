from core.interfaces import Scorer
from models.deal_scores import DealScores
from loguru import logger
from database.db_models import DetectedDeal

class SimpleScorer(Scorer):
    def __init__(self, target_profit: int, min_str: int, min_sample_size: int) -> None:
        """
        Initializes the SimpleScorer with thresholds for market evaluation.

        Args:
            target_profit (int): The net profit amount (in currency units) required
                to achieve a 100-point profit score. Values above this threshold
                are capped at 100, while values below are scaled proportionally.
            min_str (int): The minimum Sell-Through Rate (STR) percentage required
                for a product to be considered viable. Any product with an STR
                below this value will receive a score of 0 for liquidity.
            min_sample_size (int): The number of sold items required in the
                analysis to have full confidence in the data. This scales the
                'conf' (confidence) score.
        """
        self.target_profit = target_profit
        self.min_str = min_str
        self.min_sample_size = min_sample_size
        logger.debug(f"Simple Scorer initalisiert: target profit = {self.target_profit} min sell through rate: {self.min_str} good sample size: {self.min_sample_size}")

    def score_product(self, products: list[DetectedDeal]) -> list[DealScores]:
        """Iterates through detected deals to calculate individual risk and yield metrics, factoring in a baseline marketplace transaction fee."""
        logger.info(f"Simple Scorer gestartet. Zu verarbeitende Deals: {len(products)}")
        deal_count = 0
        deal_scores_container = []
        for p in products:
            profit_with_fee = p.median_sale_price - p.detected_price - (p.median_sale_price * 0.12)  # 12% eBay fee

            scores = {}

            scores['profit'] = min(100, (profit_with_fee / self.target_profit) * 100) if profit_with_fee > 0 else 0
            if p.sell_through_rate < self.min_str:
                scores['str'] = 0
            else:
                scores['str'] = min(100, p.sell_through_rate)
            if p.analysis_sample_size < self.min_sample_size:
                scores['conf'] = 0
            else:
                scores['conf'] = min(100, (p.analysis_sample_size / self.min_sample_size) * 100)
            stability_val = p.market_stability if p.market_stability is not None else 50
            scores['stability'] = stability_val
            scores['velocity'] = min(100, (p.sales_velocity / 30) * 100)
            scores['competition'] = max(0, 100 - (p.competition_count * 2))
            scores['overall'] = self.calculate_overall_score(scores)

            deal_scores = self.build_score_container(scores, p.id)
            deal_scores_container.append(deal_scores)
            deal_count += 1
        logger.success(f"Simple Scorer beendet. {deal_count} Deals wurden gescored.")
        return deal_scores_container

    def calculate_overall_score(self, scores: dict) -> int:
        """Computes a final weighted aggregate performance index, instantly dropping the rank to zero if no margin is detected."""
        weights = {
            "profit": 0.35,
            "str": 0.25,
            "stability": 0.15,
            "competition": 0.10,
            "velocity": 0.10,
            "conf": 0.05
        }

        if scores['profit'] == 0:
            return 0

        overall_score = (
                scores['profit'] * weights['profit'] +
                scores['str'] * weights['str'] +
                scores['stability'] * weights['stability'] +
                scores['competition'] * weights['competition'] +
                scores['velocity'] * weights['velocity'] +
                scores['conf'] * weights['conf']
        )

        return round(overall_score, 2)

    @staticmethod
    def build_score_container(scores: dict, product_id: str) -> DealScores:
        """Packages computed marketplace evaluation metrics into a standardized DealScores data model entity."""
        deal_scores = DealScores(
            product_id=product_id,
            score_profit=scores['profit'],
            score_STR=scores['str'],
            score_stability=scores['stability'],
            score_competition=scores['competition'],
            score_velocity=scores['velocity'],
            score_confidence=scores['conf'],
            score_overall=scores['overall']
        )
        return deal_scores
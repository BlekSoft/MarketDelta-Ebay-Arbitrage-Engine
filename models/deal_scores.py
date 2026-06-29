from dataclasses import dataclass

@dataclass
class DealScores:
    product_id: str
    score_profit: float
    score_STR: int
    score_stability: int
    score_competition: int
    score_velocity: int
    score_confidence: int
    score_overall: int
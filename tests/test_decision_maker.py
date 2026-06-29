import pytest
from collections import namedtuple
from decision_maker.decision_maker import DecisionMaker

decision_maker = DecisionMaker()

TestDeal = namedtuple('TestDeal', ['score_confidence', 'score_profit', 'score_overall'])

def test_decision_maker_run_check():
    good_deal = TestDeal(score_confidence=80, score_profit=70, score_overall=80)
    bad_confidance = TestDeal(score_confidence=30, score_profit=70, score_overall=70)
    bad_profit = TestDeal(score_confidence=70, score_profit=30, score_overall=70)
    bad_overall = TestDeal(score_confidence=70, score_profit=70, score_overall=30)
    borderline_deal = TestDeal(score_confidence=40, score_profit=50, score_overall=60)

    all_deals = [good_deal, bad_overall, bad_profit, bad_confidance, borderline_deal]

    result = decision_maker.run_check(all_deals)

    assert len(result) == 2

    assert good_deal in result
    assert borderline_deal in result

test_decision_maker_run_check()




import pytest
from collections import namedtuple
from scorers.simple_scorer import SimpleScorer


scorer = SimpleScorer(target_profit=15, min_str=30, min_sample_size=15)

TestDeal = namedtuple('TestDeal', ['median_sale_price', 'detected_price', 'sell_through_rate', 'analysis_sample_size',
                                   'market_stability', 'sales_velocity', 'competition_count', 'product_id'])

def test_simple_scorer():
    good_deal = TestDeal(median_sale_price=54, detected_price=35, sell_through_rate=80, analysis_sample_size=15, market_stability=80,
                         sales_velocity=15, competition_count=13, product_id='good_deal')
    bad_deal = TestDeal(median_sale_price=50, detected_price=51, sell_through_rate=20, analysis_sample_size=3, market_stability=30,
                         sales_velocity=1, competition_count=1, product_id='bad_deal')
    all_deals = [good_deal, bad_deal]

    results = scorer.score_product(all_deals)


    assert results[0].score_STR == good_deal.sell_through_rate
    assert results[0].score_confidence > 0
    assert results[1].score_STR == 0
    assert results[1].score_confidence == 0

    print(results)

test_simple_scorer()
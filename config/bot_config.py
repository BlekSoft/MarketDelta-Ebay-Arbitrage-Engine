from dataclasses import dataclass

@dataclass
class BotConfig:
    price_watchdog_pct_drop: int
    sold_items_api_daily_limit: int
    analyzer_max_age_days: int
    simple_scorer_target_profit: int
    simple_scorer_min_str: int
    simple_scorer_min_sample_size: int
    market_insights_price_drop_pct: int
    market_insights_min_listings: int
    get_deals_for_scorer_min_str: int
    price_filter_min_price: int
    price_filter_max_price: int
    detector_price_pct_drop: int
    detector_time_window_days: int







#TODO pct_drop prüfen
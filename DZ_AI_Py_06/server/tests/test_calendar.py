import pandas as pd

from stock_server.data.trading_calendar import next_trading_days


def test_skips_weekend_and_thanksgiving():
    days = next_trading_days(pd.Timestamp("2026-11-25"), 3)
    assert [d.strftime("%Y-%m-%d") for d in days] == ["2026-11-27", "2026-11-30", "2026-12-01"]


def test_returns_requested_count_of_weekdays_in_order():
    days = next_trading_days(pd.Timestamp("2026-03-06"), 30)
    assert len(days) == 30
    assert all(d.weekday() < 5 for d in days)
    assert days.is_monotonic_increasing

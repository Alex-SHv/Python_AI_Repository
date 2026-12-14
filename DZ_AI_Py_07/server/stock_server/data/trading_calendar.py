from functools import lru_cache

import pandas as pd
import pandas_market_calendars as mcal


@lru_cache(maxsize=1)
def _nyse():
    return mcal.get_calendar("NYSE")


def next_trading_days(last_date: pd.Timestamp, n: int) -> pd.DatetimeIndex:
    last = pd.Timestamp(last_date).normalize()
    schedule = _nyse().schedule(
        start_date=last + pd.Timedelta(days=1),
        end_date=last + pd.Timedelta(days=n * 3),
    )
    days = pd.DatetimeIndex(schedule.index)
    if len(days) < n:
        raise ValueError(f"Календарь вернул {len(days)} торговых дн. вместо {n}")
    return days[:n]

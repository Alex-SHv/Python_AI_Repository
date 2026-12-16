import pandas as pd

from stock_server.data.base import PriceProvider
from stock_server.data.cache import CachedPriceProvider


class CountingProvider(PriceProvider):
    def __init__(self) -> None:
        self.calls = 0

    def load_close(self, ticker, years):
        self.calls += 1
        return pd.Series([1.0, 2.0], index=pd.bdate_range("2024-01-01", periods=2), name="Close")


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_cache_serves_repeated_requests_until_ttl_expires():
    inner = CountingProvider()
    clock = FakeClock()
    cached = CachedPriceProvider(inner, ttl_seconds=10, clock=clock)

    cached.load_close("NVDA", 3)
    cached.load_close("NVDA", 3)
    assert inner.calls == 1

    clock.now = 11
    cached.load_close("NVDA", 3)
    assert inner.calls == 2

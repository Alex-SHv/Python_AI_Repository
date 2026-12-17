import threading
import time
from collections.abc import Callable

import pandas as pd

from .base import PriceProvider


class CachedPriceProvider(PriceProvider):
    def __init__(
        self,
        inner: PriceProvider,
        ttl_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._inner = inner
        self._ttl = ttl_seconds
        self._clock = clock
        self._store: dict[tuple[str, int], tuple[float, pd.Series]] = {}
        self._lock = threading.Lock()

    def load_close(self, ticker: str, years: int) -> pd.Series:
        key = (ticker, years)
        with self._lock:
            entry = self._store.get(key)
            if entry is not None and self._clock() - entry[0] < self._ttl:
                return entry[1]
        series = self._inner.load_close(ticker, years)
        with self._lock:
            self._store[key] = (self._clock(), series)
        return series

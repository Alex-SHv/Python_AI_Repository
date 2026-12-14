import zlib

import numpy as np
import pandas as pd

from .base import PriceProvider


class SyntheticProvider(PriceProvider):
    def __init__(self, end_date: str | None = None) -> None:
        self._end = pd.Timestamp(end_date) if end_date else None

    def load_close(self, ticker: str, years: int) -> pd.Series:
        periods = years * 252
        end = self._end or pd.Timestamp.today().normalize()
        index = pd.bdate_range(end=end, periods=periods)
        rng = np.random.default_rng(zlib.crc32(ticker.encode("utf-8")))
        start = rng.uniform(50, 400)
        returns = rng.normal(loc=0.0003, scale=0.02, size=periods)
        prices = start * np.exp(np.cumsum(returns))
        return pd.Series(np.round(prices, 2), index=index, name="Close")

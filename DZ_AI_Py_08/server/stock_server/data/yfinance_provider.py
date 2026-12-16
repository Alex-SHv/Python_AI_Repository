import logging

import pandas as pd
import yfinance as yf
from yfinance.exceptions import YFTickerMissingError

from ..errors import DataSourceError, TickerNotFoundError
from .base import PriceProvider

log = logging.getLogger(__name__)


class YFinanceProvider(PriceProvider):
    def load_close(self, ticker: str, years: int) -> pd.Series:
        try:
            df = yf.Ticker(ticker).history(period=f"{years}y", auto_adjust=True, raise_errors=True)
        except YFTickerMissingError as exc:
            raise TickerNotFoundError(f"Нет данных для тикера {ticker}") from exc
        except Exception as exc:
            raise DataSourceError(f"Источник котировок недоступен: {exc}") from exc

        if df is None or df.empty or "Close" not in df.columns:
            raise TickerNotFoundError(
                f"Нет данных для тикера {ticker}: тикер неизвестен или источник не вернул данные"
            )

        close = df["Close"].dropna().sort_index().astype(float)
        if close.empty:
            raise TickerNotFoundError(f"Нет данных для тикера {ticker}")

        index = pd.DatetimeIndex(close.index)
        if index.tz is not None:
            index = index.tz_localize(None)
        close.index = index.normalize()
        close.name = "Close"
        log.info("Загружено %d торговых дней по %s", len(close), ticker)
        return close

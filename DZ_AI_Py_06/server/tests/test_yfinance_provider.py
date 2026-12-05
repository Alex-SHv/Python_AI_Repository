import pandas as pd
import pytest
from yfinance.exceptions import YFTickerMissingError

from stock_server.data import yfinance_provider
from stock_server.data.yfinance_provider import YFinanceProvider
from stock_server.errors import DataSourceError, TickerNotFoundError


class FakeTicker:

    result = None
    error = None

    def __init__(self, symbol):
        self.symbol = symbol

    def history(self, **kwargs):
        assert kwargs.get("raise_errors") is True
        if FakeTicker.error is not None:
            raise FakeTicker.error
        return FakeTicker.result


@pytest.fixture
def fake_yf(monkeypatch):
    monkeypatch.setattr(yfinance_provider.yf, "Ticker", FakeTicker)
    FakeTicker.result, FakeTicker.error = None, None
    return FakeTicker


def _history_frame() -> pd.DataFrame:
    index = pd.bdate_range("2026-11-23", periods=4, tz="America/New_York")
    return pd.DataFrame({"Open": 1.0, "Close": [10.0, None, 12.0, 11.5], "Volume": 1}, index=index)


def test_returns_naive_sorted_close_without_gaps(fake_yf):
    fake_yf.result = _history_frame()
    close = YFinanceProvider().load_close("NVDA", 3)
    assert close.name == "Close"
    assert close.index.tz is None
    assert close.index.is_monotonic_increasing
    assert close.isna().sum() == 0
    assert close.tolist() == [10.0, 12.0, 11.5]


def test_empty_answer_means_unknown_ticker(fake_yf):
    fake_yf.result = pd.DataFrame()
    with pytest.raises(TickerNotFoundError):
        YFinanceProvider().load_close("NOPE", 3)


def test_yfinance_missing_ticker_error_maps_to_404(fake_yf):
    fake_yf.error = YFTickerMissingError("NOPE", "no data")
    with pytest.raises(TickerNotFoundError):
        YFinanceProvider().load_close("NOPE", 3)


def test_network_failure_maps_to_502(fake_yf):
    fake_yf.error = ConnectionError("Could not resolve host")
    with pytest.raises(DataSourceError) as info:
        YFinanceProvider().load_close("NVDA", 3)
    assert info.value.status_code == 502

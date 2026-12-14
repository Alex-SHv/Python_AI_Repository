import numpy as np
import pandas as pd
import pytest

from stock_server.errors import InsufficientHistoryError
from stock_server.evaluation.backtest import run_backtest
from stock_server.evaluation.metrics import errors
from stock_server.forecasting.base import Forecast
from stock_server.forecasting.naive import NaiveModel


def test_metrics_on_known_values():
    mae, rmse, mape = errors(actual=[10.0, 20.0], predicted=[11.0, 18.0])
    assert mae == pytest.approx(1.5)
    assert rmse == pytest.approx(np.sqrt(2.5))
    assert mape == pytest.approx(10.0)


def test_backtest_never_sees_the_future():
    dates = pd.bdate_range("2020-01-01", periods=200)
    values = np.arange(1, 201, dtype=float)
    seen_lengths = []

    def recording_predict(history, horizon):
        seen_lengths.append(len(history))
        return Forecast(median=np.full(horizon, history[-1]))

    result = run_backtest(dates, values, recording_predict, horizon=5, n_cuts=7, step=5)
    assert seen_lengths == [195, 190, 185, 180, 175, 170, 165]
    assert len(result.points) == 35
    for point in result.points:
        assert point.forecast_date > point.made_on
        assert point.actual == values[dates.get_loc(point.forecast_date)]


def test_naive_backtest_on_linear_series_has_known_mae():
    dates = pd.bdate_range("2020-01-01", periods=100)
    values = np.arange(1, 101, dtype=float)
    result = run_backtest(dates, values, NaiveModel().predict, horizon=5)
    assert result.mae == pytest.approx(3.0)


def test_insufficient_history_raises():
    dates = pd.bdate_range("2020-01-01", periods=40)
    with pytest.raises(InsufficientHistoryError):
        run_backtest(dates, np.arange(40.0), NaiveModel().predict, horizon=5)


def test_naive_model_repeats_last_value():
    forecast = NaiveModel().predict(np.array([1.0, 2.0, 3.0]), horizon=4)
    assert forecast.median.tolist() == [3.0, 3.0, 3.0, 3.0]
    assert forecast.q10 is None and forecast.q90 is None

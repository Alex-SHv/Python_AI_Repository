from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..errors import InsufficientHistoryError, ModelFailureError
from ..forecasting.base import Forecast
from .metrics import errors

MIN_CONTEXT = 30

PredictFn = Callable[[np.ndarray, int], Forecast]


@dataclass(frozen=True)
class BacktestPoint:
    made_on: pd.Timestamp
    made_on_price: float
    forecast_date: pd.Timestamp
    predicted: float
    actual: float

    @property
    def abs_error(self) -> float:
        return abs(self.predicted - self.actual)


@dataclass(frozen=True)
class BacktestResult:
    mae: float
    rmse: float
    mape: float
    sec_per_forecast: float
    points: tuple[BacktestPoint, ...]


def run_backtest(
    dates: pd.DatetimeIndex,
    values: np.ndarray,
    predict: PredictFn,
    horizon: int,
    n_cuts: int = 7,
    step: int = 5,
) -> BacktestResult:
    values = np.asarray(values, dtype=float)
    n = len(values)
    cuts = [n - horizon - i * step for i in range(n_cuts)]
    if cuts[-1] < MIN_CONTEXT:
        needed = MIN_CONTEXT + horizon + (n_cuts - 1) * step
        raise InsufficientHistoryError(f"Для бэктеста нужно не меньше {needed} точек истории, а есть {n}")

    points: list[BacktestPoint] = []
    started = time.perf_counter()
    for cut in cuts:
        predicted = np.asarray(predict(values[:cut], horizon).median, dtype=float)
        if not np.all(np.isfinite(predicted)):
            raise ModelFailureError("Модель вернула нечисловой прогноз при бэктесте")
        for k in range(horizon):
            points.append(
                BacktestPoint(
                    made_on=dates[cut - 1],
                    made_on_price=float(values[cut - 1]),
                    forecast_date=dates[cut + k],
                    predicted=float(predicted[k]),
                    actual=float(values[cut + k]),
                )
            )
    elapsed = time.perf_counter() - started

    mae, rmse, mape = errors([p.actual for p in points], [p.predicted for p in points])
    return BacktestResult(
        mae=mae,
        rmse=rmse,
        mape=mape,
        sec_per_forecast=elapsed / n_cuts,
        points=tuple(points),
    )

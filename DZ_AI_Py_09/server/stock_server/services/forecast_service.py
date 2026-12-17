from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..config import Settings
from ..data.base import PriceProvider
from ..data.trading_calendar import next_trading_days
from ..errors import ModelFailureError, ModelUnavailableError, UnknownModelError
from ..evaluation.backtest import BacktestResult, run_backtest
from ..forecasting.base import Forecast, ForecastModel


@dataclass(frozen=True)
class ForecastRun:
    ticker: str
    horizon: int
    history_dates: pd.DatetimeIndex
    history_close: np.ndarray
    forecast_dates: pd.DatetimeIndex
    forecasts: dict[str, Forecast]

    @property
    def last_date(self) -> pd.Timestamp:
        return self.history_dates[-1]

    @property
    def last_price(self) -> float:
        return float(self.history_close[-1])


class ForecastService:
    def __init__(
        self,
        provider: PriceProvider,
        models: Mapping[str, ForecastModel],
        settings: Settings,
    ) -> None:
        self._provider = provider
        self._models = dict(models)
        self._settings = settings

    def list_models(self) -> list[ForecastModel]:
        return list(self._models.values())

    def default_tickers(self) -> list[str]:
        return list(self._settings.tickers)

    def selected_model_names(self, names: Sequence[str]) -> list[str]:
        """Какие модели запустятся для этого запроса (пустой список — все доступные).

        Нужен, чтобы посчитать цену до расчёта. Неизвестная или недоступная модель
        даёт ту же ошибку, что и сам расчёт.
        """
        return [m.name for m in self._select_models(names)]

    def forecast(self, ticker: str, horizon: int, model_names: Sequence[str]) -> ForecastRun:
        models = self._prepare(model_names)
        close = self._provider.load_close(ticker, self._settings.history_years)
        values = close.to_numpy(dtype=float)
        forecasts = {m.name: self._checked(m, m.predict(values, horizon)) for m in models}
        return ForecastRun(
            ticker=ticker,
            horizon=horizon,
            history_dates=pd.DatetimeIndex(close.index),
            history_close=values,
            forecast_dates=next_trading_days(close.index[-1], horizon),
            forecasts=forecasts,
        )

    def backtest(self, ticker: str, horizon: int, model_names: Sequence[str]) -> dict[str, BacktestResult]:
        models = self._prepare(model_names)
        close = self._provider.load_close(ticker, self._settings.history_years)
        values = close.to_numpy(dtype=float)
        dates = pd.DatetimeIndex(close.index)
        return {
            m.name: run_backtest(
                dates=dates,
                values=values,
                predict=m.predict,
                horizon=horizon,
                n_cuts=self._settings.backtest_cuts,
                step=self._settings.backtest_step,
            )
            for m in models
        }

    def _prepare(self, names: Sequence[str]) -> list[ForecastModel]:
        models = self._select_models(names)
        for model in models:
            model.warmup()
        return models

    def _select_models(self, names: Sequence[str]) -> list[ForecastModel]:
        if not names:
            return [m for m in self._models.values() if m.is_available()]
        selected: list[ForecastModel] = []
        for name in dict.fromkeys(names):
            if name not in self._models:
                raise UnknownModelError(f"Нет модели «{name}». Доступны: {', '.join(self._models)}")
            model = self._models[name]
            if not model.is_available():
                raise ModelUnavailableError(f"Модель «{name}» недоступна: не установлены её зависимости")
            selected.append(model)
        return selected

    @staticmethod
    def _checked(model: ForecastModel, forecast: Forecast) -> Forecast:
        arrays = (forecast.median, forecast.q10, forecast.q90)
        if any(a is not None and not np.all(np.isfinite(a)) for a in arrays):
            raise ModelFailureError(f"Модель «{model.name}» вернула нечисловой прогноз")
        return forecast

"""Сохранение результатов в CSV. Имена файлов и колонки совпадают с прежней версией проекта."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .schemas import BacktestReport, ForecastResult

PREDICTION_COLUMNS = [
    "company",
    "model",
    "forecast_made_on",
    "last_actual_price",
    "forecast_date",
    "predicted_price",
    "actual_price",
    "abs_error",
]
COMPARISON_COLUMNS = ["Модель", "Компания", "Горизонт", "MAE", "RMSE", "MAPE, %", "Время на прогноз, с"]


class ResultsCollector:
    """Копит строки из ответов сервера и записывает два CSV-файла."""

    def __init__(self) -> None:
        self._predictions: list[dict] = []
        self._comparison: list[dict] = []

    def is_empty(self) -> bool:
        return not self._predictions and not self._comparison

    def add_forecast(self, forecast: ForecastResult) -> None:
        """Живые прогнозы: фактической цены на будущие даты ещё нет, поэтому колонки пустые."""
        for mf in forecast.forecasts:
            for date, value in zip(forecast.forecast_dates, mf.median):
                self._predictions.append({
                    "company": forecast.ticker,
                    "model": mf.model,
                    "forecast_made_on": forecast.last_date,
                    "last_actual_price": round(forecast.last_price, 2),
                    "forecast_date": date,
                    "predicted_price": round(float(value), 2),
                    "actual_price": None,
                    "abs_error": None,
                })

    def add_backtest(self, report: BacktestReport) -> None:
        for mb in report.results:
            m = mb.metrics
            self._comparison.append({
                "Модель": mb.model,
                "Компания": report.ticker,
                "Горизонт": report.horizon,
                "MAE": round(m.mae, 3),
                "RMSE": round(m.rmse, 3),
                "MAPE, %": round(m.mape, 2),
                "Время на прогноз, с": round(m.sec_per_forecast, 3),
            })
            for p in mb.points:
                self._predictions.append({
                    "company": report.ticker,
                    "model": mb.model,
                    "forecast_made_on": p.made_on,
                    "last_actual_price": round(p.made_on_price, 2),
                    "forecast_date": p.forecast_date,
                    "predicted_price": round(p.predicted, 2),
                    "actual_price": round(p.actual, 2),
                    "abs_error": round(p.abs_error, 2),
                })

    def write(self, results_dir: Path) -> tuple[Path, Path]:
        results_dir = Path(results_dir)
        results_dir.mkdir(parents=True, exist_ok=True)
        predictions_path = results_dir / "stock_predictions.csv"
        comparison_path = results_dir / "model_comparison.csv"
        pd.DataFrame(self._predictions, columns=PREDICTION_COLUMNS).to_csv(
            predictions_path, index=False, encoding="utf-8-sig"
        )
        pd.DataFrame(self._comparison, columns=COMPARISON_COLUMNS).to_csv(
            comparison_path, index=False, encoding="utf-8-sig"
        )
        return predictions_path, comparison_path

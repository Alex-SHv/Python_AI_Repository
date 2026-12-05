import numpy as np
import pandas as pd

from stock_client.charts import plot_forecast
from stock_client.schemas import ModelForecast


def _history() -> pd.Series:
    return pd.Series(np.linspace(100, 130, 300), index=pd.bdate_range("2025-01-01", periods=300), name="Close")


def test_chart_with_quantile_band_is_written(tmp_path):
    history = _history()
    dates = pd.bdate_range(history.index[-1] + pd.Timedelta(days=1), periods=10)
    forecast = ModelForecast(
        model="Chronos-Bolt",
        median=np.linspace(130, 133, 10).tolist(),
        q10=np.linspace(125, 127, 10).tolist(),
        q90=np.linspace(135, 140, 10).tolist(),
    )
    path = plot_forecast("NVDA", history, dates, forecast, 10, tmp_path / "charts" / "NVDA_Chronos-Bolt_10d.png")
    assert path.exists() and path.stat().st_size > 10_000


def test_chart_without_band_is_written(tmp_path):
    history = _history()
    dates = pd.bdate_range(history.index[-1] + pd.Timedelta(days=1), periods=5)
    forecast = ModelForecast(model="Naive", median=[130.0] * 5)
    path = plot_forecast("NVDA", history, dates, forecast, 5, tmp_path / "NVDA_Naive_5d.png")
    assert path.exists() and path.stat().st_size > 10_000

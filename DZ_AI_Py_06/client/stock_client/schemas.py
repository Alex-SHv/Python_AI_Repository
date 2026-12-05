from datetime import date

from pydantic import BaseModel


class HealthInfo(BaseModel):
    status: str
    data_source: str
    version: str


class ModelInfo(BaseModel):
    name: str
    description: str
    has_quantiles: bool
    available: bool


class ModelForecast(BaseModel):
    model: str
    median: list[float]
    q10: list[float] | None = None
    q90: list[float] | None = None


class ForecastResult(BaseModel):
    ticker: str
    horizon: int
    last_date: date
    last_price: float
    history_dates: list[date]
    history_close: list[float]
    forecast_dates: list[date]
    forecasts: list[ModelForecast]


class BacktestMetrics(BaseModel):
    mae: float
    rmse: float
    mape: float
    sec_per_forecast: float


class BacktestPoint(BaseModel):
    made_on: date
    made_on_price: float
    forecast_date: date
    predicted: float
    actual: float
    abs_error: float


class ModelBacktest(BaseModel):
    model: str
    metrics: BacktestMetrics
    points: list[BacktestPoint]


class BacktestReport(BaseModel):
    ticker: str
    horizon: int
    results: list[ModelBacktest]

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Ticker = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        min_length=1,
        max_length=15,
        pattern=r"^[A-Za-z0-9.\-^=]+$",
    ),
]
Horizon = Literal[5, 10, 30]


class ForecastRequest(BaseModel):
    ticker: Ticker = Field(description="Тикер, например NVDA")
    horizon: Horizon = Field(description="Горизонт в торговых днях: 5, 10 или 30")
    models: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="Названия моделей; пустой список означает все доступные модели",
    )
    participant_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Идентификатор участника A/B-тестирования",
    )


class HealthResponse(BaseModel):
    status: Literal["ok"]
    data_source: str
    version: str


class ModelInfo(BaseModel):
    name: str
    description: str
    has_quantiles: bool
    available: bool


class ModelsResponse(BaseModel):
    models: list[ModelInfo]


class TickersResponse(BaseModel):
    tickers: list[str]


class ModelForecast(BaseModel):
    model: str
    median: list[float]
    q10: list[float] | None = None
    q90: list[float] | None = None


class ForecastResponse(BaseModel):
    ticker: str
    horizon: int
    last_date: date
    last_price: float
    history_dates: list[date] = Field(description="Даты истории; параллельны history_close")
    history_close: list[float]
    forecast_dates: list[date] = Field(description="Торговые дни прогноза; параллельны median моделей")
    forecasts: list[ModelForecast]


class BacktestMetrics(BaseModel):
    mae: float
    rmse: float
    mape: float
    sec_per_forecast: float


class BacktestPointOut(BaseModel):
    made_on: date
    made_on_price: float
    forecast_date: date
    predicted: float
    actual: float
    abs_error: float


class ModelBacktest(BaseModel):
    model: str
    metrics: BacktestMetrics
    points: list[BacktestPointOut]


class BacktestResponse(BaseModel):
    ticker: str
    horizon: int
    results: list[ModelBacktest]


class TokenUsageResponse(BaseModel):
    enabled: bool = Field(description="Включён ли учёт внутренних токенов")
    subject: str = Field(description="Кого учитываем: participant:<id> или ip:<адрес>")
    daily_limit: int
    used: int
    remaining: int
    resets_at: datetime = Field(description="Когда начнутся новые сутки квоты (UTC)")
    max_per_request: int = Field(description="Максимальная стоимость одного запроса")
    prices: dict[str, int] = Field(description="Цена прогноза одной моделью")
    backtest_multiplier: int = Field(description="Бэктест стоит цену прогноза, умноженную на это число")

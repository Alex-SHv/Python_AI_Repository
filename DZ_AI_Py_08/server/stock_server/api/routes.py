import json
import time

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import __version__
from ..admin.database import get_db
from ..admin.models import Event
from ..evaluation.backtest import BacktestResult
from ..services.ab_testing import assign_variant
from ..services.forecast_service import ForecastRun, ForecastService
from .schemas import (
    BacktestMetrics,
    BacktestPointOut,
    BacktestResponse,
    ForecastRequest,
    ForecastResponse,
    HealthResponse,
    ModelBacktest,
    ModelForecast,
    ModelInfo,
    ModelsResponse,
    TickersResponse,
)


router = APIRouter(prefix="/api/v1")

# Активный эксперимент для обычного прогнозирования
AB_EXPERIMENT_ID = 2

# Связь вариантов A/B с именами моделей
MODEL_MAPPING = {
    "naive": "Naive",
    "chronos": "Chronos-Bolt",
}


def _service(request: Request) -> ForecastService:
    return request.app.state.service


@router.get("/health", response_model=HealthResponse, tags=["service"])
def health(request: Request) -> HealthResponse:
    return HealthResponse(
        status="ok",
        data_source=request.app.state.settings.data_source,
        version=__version__,
    )


@router.get("/models", response_model=ModelsResponse, tags=["catalog"])
def list_models(request: Request) -> ModelsResponse:
    return ModelsResponse(
        models=[
            ModelInfo(
                name=m.name,
                description=m.description,
                has_quantiles=m.has_quantiles,
                available=m.is_available(),
            )
            for m in _service(request).list_models()
        ]
    )


@router.get("/tickers", response_model=TickersResponse, tags=["catalog"])
def list_tickers(request: Request) -> TickersResponse:
    return TickersResponse(tickers=_service(request).default_tickers())


# Обычный прогноз с поддержкой A/B-тестирования
@router.post("/forecasts", response_model=ForecastResponse, tags=["forecast"])
def create_forecast(
    body: ForecastRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ForecastResponse:

    # Если участник передан, используем A/B-тестирование
    if body.participant_id is not None:

        # 1. Получаем стабильное назначение участника
        try:
            assignment = assign_variant(
                db=db,
                experiment_id=AB_EXPERIMENT_ID,
                participant_id=body.participant_id,
            )
        except ValueError as error:
            raise HTTPException(
                status_code=409,
                detail=str(error),
            )

        # 2. Определяем назначенную модель
        model_name = MODEL_MAPPING.get(assignment.variant)

        if model_name is None:
            raise HTTPException(
                status_code=422,
                detail="Неизвестный вариант алгоритма",
            )

        # 3. Выполняем прогноз только назначенной моделью
        started = time.perf_counter()

        run = _service(request).forecast(
            ticker=body.ticker,
            horizon=body.horizon,
            model_names=[model_name],
        )

        elapsed = time.perf_counter() - started

        # 4. Сохраняем событие обычного прогнозирования
        event = Event(
            experiment_id=AB_EXPERIMENT_ID,
            participant_id=body.participant_id,
            variant=assignment.variant,
            event_type="forecast_completed",
            metric_value=None,
            details_json=json.dumps(
                {
                    "ticker": body.ticker,
                    "horizon": body.horizon,
                    "model_name": model_name,
                    "execution_seconds": round(elapsed, 4),
                },
                ensure_ascii=False,
            ),
        )

        db.add(event)
        db.commit()

        return _to_forecast_response(run)

    # 5. Если участник не указан — прежний режим прогнозирования
    run = _service(request).forecast(
        body.ticker,
        body.horizon,
        body.models,
    )

    return _to_forecast_response(run)


@router.post("/backtests", response_model=BacktestResponse, tags=["forecast"])
def create_backtest(
    body: ForecastRequest,
    request: Request,
) -> BacktestResponse:
    results = _service(request).backtest(
        body.ticker,
        body.horizon,
        body.models,
    )
    return _to_backtest_response(body.ticker, body.horizon, results)


def _floats(values) -> list[float]:
    return np.asarray(values, dtype=float).tolist()


def _to_forecast_response(run: ForecastRun) -> ForecastResponse:
    return ForecastResponse(
        ticker=run.ticker,
        horizon=run.horizon,
        last_date=run.last_date.date(),
        last_price=run.last_price,
        history_dates=[d.date() for d in run.history_dates],
        history_close=_floats(run.history_close),
        forecast_dates=[d.date() for d in run.forecast_dates],
        forecasts=[
            ModelForecast(
                model=name,
                median=_floats(fc.median),
                q10=_floats(fc.q10) if fc.q10 is not None else None,
                q90=_floats(fc.q90) if fc.q90 is not None else None,
            )
            for name, fc in run.forecasts.items()
        ],
    )


def _to_backtest_response(
    ticker: str,
    horizon: int,
    results: dict[str, BacktestResult],
) -> BacktestResponse:
    return BacktestResponse(
        ticker=ticker,
        horizon=horizon,
        results=[
            ModelBacktest(
                model=name,
                metrics=BacktestMetrics(
                    mae=res.mae,
                    rmse=res.rmse,
                    mape=res.mape,
                    sec_per_forecast=res.sec_per_forecast,
                ),
                points=[
                    BacktestPointOut(
                        made_on=p.made_on.date(),
                        made_on_price=p.made_on_price,
                        forecast_date=p.forecast_date.date(),
                        predicted=p.predicted,
                        actual=p.actual,
                        abs_error=p.abs_error,
                    )
                    for p in res.points
                ],
            )
            for name, res in results.items()
        ],
    )
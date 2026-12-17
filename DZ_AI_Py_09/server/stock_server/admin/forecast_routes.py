import json
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .database import get_db
from .models import Event
from ..services.ab_testing import assign_variant
from ..api.routes import _to_forecast_response
from ..api.schemas import ForecastResponse, Ticker, Horizon
from ..api.tokens import get_budget, request_subject, set_token_headers


router = APIRouter(
    prefix="/api/v1/experiments",
    tags=["A/B Testing Forecast"]
)


# Связь ключей A/B с настоящими именами моделей
MODEL_MAPPING = {
    "naive": "Naive",
    "chronos": "Chronos-Bolt"
}


class ExperimentForecastRequest(BaseModel):
    participant_id: str = Field(
        min_length=1,
        max_length=100
    )

    ticker: Ticker

    horizon: Horizon


@router.post(
    "/{experiment_id}/forecast",
    response_model=ForecastResponse
)
def run_experiment_forecast(
    experiment_id: int,
    body: ExperimentForecastRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    # 1. Получаем назначенный алгоритм
    try:
        assignment = assign_variant(
            db=db,
            experiment_id=experiment_id,
            participant_id=body.participant_id
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    # 2. Преобразуем ключ A/B в имя модели FastAPI
    model_name = MODEL_MAPPING.get(assignment.variant)

    if model_name is None:
        raise HTTPException(
            status_code=422,
            detail="Неизвестный вариант алгоритма"
        )

    # 3. Запускаем настоящий прогноз
    service = request.app.state.service

    budget = get_budget(request)
    subject = request_subject(request, body.participant_id)
    details = {"ticker": body.ticker, "horizon": body.horizon, "models": [model_name]}

    with budget.charge(
        db, subject, "forecast", budget.forecast_cost([model_name]), details
    ) as receipt:
        started = time.perf_counter()

        run = service.forecast(
            ticker=body.ticker,
            horizon=body.horizon,
            model_names=[model_name]
        )

        elapsed = time.perf_counter() - started

        # 4. Сохраняем событие в SQLite
        event = Event(
            experiment_id=experiment_id,
            participant_id=body.participant_id,
            variant=assignment.variant,
            event_type="forecast_completed",
            metric_value=None,
            details_json=json.dumps({
                "ticker": body.ticker,
                "horizon": body.horizon,
                "model_name": model_name,
                "execution_seconds": round(elapsed, 4)
            })
        )

        db.add(event)
        db.commit()

    set_token_headers(response, receipt)

    # 5. Возвращаем стандартный ответ Stock Predictor
    return _to_forecast_response(run)
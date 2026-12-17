import json

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .database import get_db
from .models import Event, Assignment
from ..api.tokens import get_budget, request_subject, set_token_headers
from ..services.ab_testing import assign_variant


router = APIRouter(
    prefix="/api/v1/experiments",
    tags=["A/B Testing Analytics"]
)

MODEL_MAPPING = {
    "naive": "Naive",
    "chronos": "Chronos-Bolt"
}


class BacktestRequest(BaseModel):
    participant_id: str
    ticker: str
    horizon: int


@router.post("/{experiment_id}/backtest")
def run_experiment_backtest(
    experiment_id: int,
    body: BacktestRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    # Получаем назначенный алгоритм
    try:
        assignment = assign_variant(
            db,
            experiment_id,
            body.participant_id
        )
    except ValueError as error:
        raise HTTPException(409, str(error))

    model_name = MODEL_MAPPING.get(assignment.variant)

    if not model_name:
        raise HTTPException(422, "Неизвестный алгоритм")

    # Запускаем существующий бэктест проекта
    service = request.app.state.service
    budget = get_budget(request)
    subject = request_subject(request, body.participant_id)
    token_details = {"ticker": body.ticker, "horizon": body.horizon, "models": [model_name]}

    with budget.charge(
        db, subject, "backtest", budget.backtest_cost([model_name]), token_details
    ) as receipt:
        try:
            results = service.backtest(
                ticker=body.ticker,
                horizon=body.horizon,
                model_names=[model_name]
            )
        except Exception as error:
            raise HTTPException(422, str(error))

        result = results[model_name]

        # Сохраняем все метрики
        details = {
            "ticker": body.ticker,
            "horizon": body.horizon,
            "model": model_name,
            "mae": result.mae,
            "rmse": result.rmse,
            "mape": result.mape,
            "sec_per_forecast": result.sec_per_forecast
        }

        event = Event(
            experiment_id=experiment_id,
            participant_id=body.participant_id,
            variant=assignment.variant,
            event_type="backtest_completed",
            metric_value=result.mae,
            details_json=json.dumps(details)
        )

        db.add(event)
        db.commit()

    set_token_headers(response, receipt)

    return details


@router.get("/{experiment_id}/analytics")
def get_experiment_analytics(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    # --------------------------------
    # 1. Получаем события бэктестов
    # --------------------------------

    backtest_events = (
        db.query(Event)
        .filter(
            Event.experiment_id == experiment_id,
            Event.event_type == "backtest_completed"
        )
        .all()
    )

    backtest_variants = defaultdict(list)

    for event in backtest_events:
        details = json.loads(event.details_json)

        backtest_variants[event.variant].append(details)

    backtest_summary = {}

    for variant, records in backtest_variants.items():
        count = len(records)

        backtest_summary[variant] = {
            "backtests": count,
            "average_mae": sum(
                r["mae"] for r in records
            ) / count,
            "average_rmse": sum(
                r["rmse"] for r in records
            ) / count,
            "average_mape": sum(
                r["mape"] for r in records
            ) / count,
            "average_seconds": sum(
                r["sec_per_forecast"] for r in records
            ) / count
        }

    # --------------------------------
    # 2. Получаем обычные прогнозы
    # --------------------------------

    forecast_events = (
        db.query(Event)
        .filter(
            Event.experiment_id == experiment_id,
            Event.event_type == "forecast_completed"
        )
        .all()
    )

    forecast_variants = defaultdict(list)

    for event in forecast_events:
        details = json.loads(event.details_json)

        forecast_variants[event.variant].append(details)

    forecast_summary = {}

    for variant, records in forecast_variants.items():
        count = len(records)

        forecast_summary[variant] = {
            "forecasts": count,
            "average_seconds": sum(
                r["execution_seconds"] for r in records
            ) / count
        }

    # --------------------------------
    # 3. Считаем участников
    # --------------------------------

    assignments = (
        db.query(Assignment)
        .filter(
            Assignment.experiment_id == experiment_id
        )
        .all()
    )

    assignment_summary = {}

    for assignment in assignments:
        variant = assignment.variant

        if variant not in assignment_summary:
            assignment_summary[variant] = 0

        assignment_summary[variant] += 1

    # --------------------------------
    # 4. Возвращаем общую аналитику
    # --------------------------------

    return {
        "experiment_id": experiment_id,

        "total_backtests": len(backtest_events),

        "variants": backtest_summary,

        "total_forecasts": len(forecast_events),

        "forecast_variants": forecast_summary,

        "total_participants": len(assignments),

        "assignment_variants": assignment_summary
    }
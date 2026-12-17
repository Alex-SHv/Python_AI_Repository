import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .database import get_db
from .models import Experiment, Assignment, Event
from .schemas import (
    ExperimentCreate,
    ExperimentUpdate,
    ExperimentResponse,
)

router = APIRouter(
    prefix="/api/v1/admin/experiments",
    tags=["A/B Testing Admin"]
)

ALLOWED_MODELS = {"naive", "chronos"}


def validate_config(config: dict):
    """Проверка конфигурации эксперимента."""

    variants = config.get("variants")

    if not isinstance(variants, dict) or len(variants) < 2:
        raise HTTPException(
            status_code=422,
            detail="Нужно указать минимум два варианта алгоритма"
        )

    total_weight = 0

    for model_name, settings in variants.items():

        if model_name not in ALLOWED_MODELS:
            raise HTTPException(
                status_code=422,
                detail=f"Неизвестный алгоритм: {model_name}"
            )

        if not isinstance(settings, dict):
            raise HTTPException(
                status_code=422,
                detail=f"Некорректные настройки: {model_name}"
            )

        weight = settings.get("weight")

        if (
            not isinstance(weight, (int, float))
            or isinstance(weight, bool)
            or weight <= 0
        ):
            raise HTTPException(
                status_code=422,
                detail=f"Некорректный вес алгоритма: {model_name}"
            )

        total_weight += weight

    if abs(total_weight - 100) > 0.000001:
        raise HTTPException(
            status_code=422,
            detail="Сумма весов алгоритмов должна равняться 100"
        )


def to_response(experiment: Experiment):
    return ExperimentResponse(
        id=experiment.id,
        name=experiment.name,
        description=experiment.description,
        status=experiment.status,
        config=json.loads(experiment.config_json),
        created_at=experiment.created_at,
        updated_at=experiment.updated_at,
    )


# Получить список экспериментов
@router.get("", response_model=list[ExperimentResponse])
def list_experiments(db: Session = Depends(get_db)):

    experiments = (
        db.query(Experiment)
        .order_by(Experiment.id.desc())
        .all()
    )

    return [to_response(item) for item in experiments]


# Получить один эксперимент
@router.get("/{experiment_id}", response_model=ExperimentResponse)
def get_experiment(
    experiment_id: int,
    db: Session = Depends(get_db)
):

    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id
    ).first()

    if not experiment:
        raise HTTPException(404, "Эксперимент не найден")

    return to_response(experiment)


# Создать эксперимент
@router.post("", response_model=ExperimentResponse, status_code=201)
def create_experiment(
    body: ExperimentCreate,
    db: Session = Depends(get_db)
):

    validate_config(body.config)

    experiment = Experiment(
        name=body.name,
        description=body.description,
        status=body.status,
        config_json=json.dumps(body.config, ensure_ascii=False),
    )

    db.add(experiment)
    db.commit()
    db.refresh(experiment)

    return to_response(experiment)


# Изменить эксперимент
@router.put("/{experiment_id}", response_model=ExperimentResponse)
def update_experiment(
    experiment_id: int,
    body: ExperimentUpdate,
    db: Session = Depends(get_db)
):

    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id
    ).first()

    if not experiment:
        raise HTTPException(404, "Эксперимент не найден")

    data = body.model_dump(exclude_unset=True)

    if "config" in data and data["config"] is not None:
        validate_config(data["config"])
        experiment.config_json = json.dumps(
            data["config"],
            ensure_ascii=False
        )

    for field in ("name", "description", "status"):
        if field in data and data[field] is not None:
            setattr(experiment, field, data[field])

    db.commit()
    db.refresh(experiment)

    return to_response(experiment)


# Удалить эксперимент
@router.delete("/{experiment_id}")
def delete_experiment(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    experiment = db.query(Experiment).filter(
        Experiment.id == experiment_id
    ).first()

    if not experiment:
        raise HTTPException(404, "Эксперимент не найден")

    try:
        # Удаляем связанные события
        db.query(Event).filter(
            Event.experiment_id == experiment_id
        ).delete(synchronize_session=False)

        # Удаляем назначения пользователей
        db.query(Assignment).filter(
            Assignment.experiment_id == experiment_id
        ).delete(synchronize_session=False)

        # Удаляем эксперимент
        db.delete(experiment)

        db.commit()

        return {
            "message": "Эксперимент и связанные данные удалены",
            "id": experiment_id
        }

    except Exception:
        db.rollback()
        raise
import hashlib
import json

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..admin.models import Experiment, Assignment


def choose_variant(
    participant_id: str,
    experiment_id: int,
    config: dict
) -> str:
    """
    Выбирает алгоритм с учётом весов.
    Для одного участника и эксперимента
    результат всегда одинаковый.
    """

    variants = config["variants"]

    # Создаём стабильное число от 0 до 1
    value = f"{experiment_id}:{participant_id}"

    digest = hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()

    number = int(digest, 16) / (16 ** 64)

    # Выбираем вариант по весу
    current_weight = 0

    for variant_name, settings in variants.items():
        current_weight += settings["weight"] / 100

        if number < current_weight:
            return variant_name

    # Защита от погрешности вычислений
    return list(variants.keys())[-1]


def assign_variant(
    db: Session,
    experiment_id: int,
    participant_id: str
) -> Assignment:

    # Проверяем существующее назначение
    existing = (
        db.query(Assignment)
        .filter(
            Assignment.experiment_id == experiment_id,
            Assignment.participant_id == participant_id
        )
        .first()
    )

    if existing:
        return existing

    # Получаем эксперимент
    experiment = (
        db.query(Experiment)
        .filter(Experiment.id == experiment_id)
        .first()
    )

    if not experiment:
        raise ValueError("Эксперимент не найден")

    if experiment.status != "active":
        raise ValueError("Эксперимент не активен")

    config = json.loads(experiment.config_json)

    # Определяем алгоритм
    variant = choose_variant(
        participant_id,
        experiment_id,
        config
    )

    assignment = Assignment(
        experiment_id=experiment_id,
        participant_id=participant_id,
        variant=variant
    )

    db.add(assignment)

    try:
        db.commit()
        db.refresh(assignment)
        return assignment

    except IntegrityError:
        # Защита от одновременного назначения
        db.rollback()

        existing = (
            db.query(Assignment)
            .filter(
                Assignment.experiment_id == experiment_id,
                Assignment.participant_id == participant_id
            )
            .first()
        )

        if existing:
            return existing

        raise
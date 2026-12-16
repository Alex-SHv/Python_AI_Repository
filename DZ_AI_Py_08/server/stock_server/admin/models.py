from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
)

from .database import Base


# 1. Таблица экспериментов
class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(150), nullable=False)

    description = Column(Text, nullable=True)

    status = Column(String(20), default="draft", nullable=False)

    # JSON с настройками эксперимента
    config_json = Column(Text, nullable=False)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )


# 2. Таблица назначений пользователей
class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)

    experiment_id = Column(
        Integer,
        ForeignKey("experiments.id"),
        nullable=False
    )

    # ID участника (пользователь или анонимный посетитель)
    participant_id = Column(String(100), nullable=False)

    # Назначенный алгоритм: naive, chronos и т.д.
    variant = Column(String(100), nullable=False)

    assigned_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "experiment_id",
            "participant_id",
            name="uq_experiment_participant"
        ),
        Index("ix_assignments_participant", "participant_id"),
    )


# 3. Таблица событий эксперимента
class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)

    experiment_id = Column(
        Integer,
        ForeignKey("experiments.id"),
        nullable=False
    )

    participant_id = Column(String(100), nullable=False)

    # Какой алгоритм использовался
    variant = Column(String(100), nullable=False)

    # Например: forecast_completed, forecast_error
    event_type = Column(String(100), nullable=False)

    # Например: MAE или RMSE
    metric_value = Column(Float, nullable=True)

    # Дополнительные данные в JSON
    details_json = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    __table_args__ = (
        Index("ix_events_experiment", "experiment_id"),
        Index("ix_events_participant", "participant_id"),
    )
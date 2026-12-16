from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class ExperimentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None

    status: Literal[
        "draft",
        "active",
        "paused",
        "finished"
    ] = "draft"

    # Конфигурация алгоритмов
    config: dict


class ExperimentUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    description: str | None = None

    status: Literal[
        "draft",
        "active",
        "paused",
        "finished"
    ] | None = None

    config: dict | None = None


class ExperimentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    status: str
    config: dict
    created_at: datetime
    updated_at: datetime
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .database import get_db
from ..api.schemas import TokenUsageResponse
from ..api.tokens import get_budget, usage_response


router = APIRouter(
    prefix="/api/v1/admin/tokens",
    tags=["Token Limits Admin"]
)


class TokenLimitUpdate(BaseModel):
    # None возвращает лимит по умолчанию, 0 запрещает использование
    daily_limit: int | None = Field(default=None, ge=0)


# Состояние квоты субъекта: participant:<id> или ip:<адрес>
@router.get("/{subject}", response_model=TokenUsageResponse)
def get_token_usage(
    subject: str,
    request: Request,
    db: Session = Depends(get_db)
):
    usage = get_budget(request).usage(db, subject)

    return usage_response(request, usage)


# Задать персональный суточный лимит
@router.put("/{subject}/limit", response_model=TokenUsageResponse)
def set_token_limit(
    subject: str,
    body: TokenLimitUpdate,
    request: Request,
    db: Session = Depends(get_db)
):
    usage = get_budget(request).set_daily_limit(db, subject, body.daily_limit)

    return usage_response(request, usage)

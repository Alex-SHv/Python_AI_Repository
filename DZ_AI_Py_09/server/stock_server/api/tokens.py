"""Связка HTTP и внутренних токенов: субъект учёта, доступ к бюджету, заголовки ответа."""

from __future__ import annotations

from datetime import timezone

from fastapi import Request, Response

from ..services.token_budget import TokenBudget, TokenReceipt, TokenUsage, subject_for
from .schemas import TokenUsageResponse


def get_budget(request: Request) -> TokenBudget:
    return request.app.state.token_budget


def request_subject(request: Request, participant_id: str | None) -> str:
    client_host = request.client.host if request.client else None
    return subject_for(participant_id, client_host)


def set_token_headers(response: Response, receipt: TokenReceipt | None) -> None:
    """Сообщает клиенту, сколько списано и сколько осталось. При выключенных токенах заголовков нет."""
    if receipt is None:
        return
    response.headers["X-Tokens-Charged"] = str(receipt.cost)
    response.headers["X-Tokens-Remaining"] = str(receipt.usage.remaining)
    response.headers["X-Tokens-Limit"] = str(receipt.usage.limit)


def usage_response(request: Request, usage: TokenUsage) -> TokenUsageResponse:
    """Состояние квоты и прейскурант в виде ответа API."""
    budget = get_budget(request)
    model_names = [model.name for model in request.app.state.service.list_models()]
    return TokenUsageResponse(
        enabled=budget.enabled,
        subject=usage.subject,
        daily_limit=usage.limit,
        used=usage.used,
        remaining=usage.remaining,
        resets_at=usage.resets_at.replace(tzinfo=timezone.utc),  # в БД время UTC без tzinfo; в API — с «Z»
        max_per_request=budget.max_per_request,
        prices=budget.price_table(model_names),
        backtest_multiplier=budget.backtest_multiplier,
    )

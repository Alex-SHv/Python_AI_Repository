"""Внутренние токены: цена запросов, лимиты и журнал списаний.

Внутренний токен — единица учёта нагрузки на сервер. Он не связан с токенами языковых
моделей, но устроен по тому же принципу: у каждой операции есть цена, у каждого субъекта
есть квота на период, а фактическое использование записывается в журнал.

Правила:

* прогноз стоит сумму цен выбранных моделей; бэктест — то же, умноженное на число точек
  отсечения (`backtest_cuts`), потому что на каждой точке модель считает прогноз заново;
* один запрос не может стоить больше `token_max_per_request` (аналог предела контекста);
* за календарные сутки UTC субъект тратит не больше своей квоты, а все вместе — не больше
  необязательного общего потолка;
* токены резервируются до расчёта, а при любой ошибке возвращаются: за результат, которого
  не было, платить не нужно.

Модуль не знает про HTTP. Ошибки — доменные (`errors.py`), их превращает в ответы слой API.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..admin.models import TokenAccount, TokenLedger
from ..config import Settings
from ..errors import TokenLimitExceededError, TokenRequestTooLargeError

logger = logging.getLogger(__name__)

Operation = Literal["forecast", "backtest"]

RESERVED = "reserved"
COMMITTED = "committed"
REFUNDED = "refunded"


def utc_now() -> datetime:
    """Текущее время UTC без tzinfo: SQLite хранит даты без часового пояса."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def subject_for(participant_id: str | None, client_host: str | None) -> str:
    """Кого учитываем: участника, если он указан, иначе IP-адрес клиента."""
    if participant_id is not None:
        return f"participant:{participant_id}"
    return f"ip:{client_host or 'unknown'}"


@dataclass(frozen=True, slots=True)
class TokenUsage:
    """Состояние квоты субъекта на текущие сутки."""

    subject: str
    limit: int
    used: int
    resets_at: datetime

    @property
    def remaining(self) -> int:
        return max(self.limit - self.used, 0)


@dataclass(frozen=True, slots=True)
class TokenReceipt:
    """Квитанция о списании: что и сколько списано и сколько осталось после этого."""

    entry_id: int
    cost: int
    usage: TokenUsage


class TokenBudget:
    def __init__(self, settings: Settings, clock: Callable[[], datetime] = utc_now) -> None:
        self._settings = settings
        self._clock = clock
        # Проверка квоты и запись в журнал должны быть неделимы, иначе два параллельных запроса
        # пройдут проверку по одному и тому же остатку. Блокировка работает внутри одного процесса.
        self._lock = threading.Lock()

    @property
    def enabled(self) -> bool:
        return self._settings.tokens_enabled

    # ---- цены ----

    def forecast_cost(self, model_names: Sequence[str]) -> int:
        return sum(self._settings.token_price(name) for name in model_names)

    def backtest_cost(self, model_names: Sequence[str]) -> int:
        return self.forecast_cost(model_names) * self._settings.backtest_cuts

    def price_table(self, model_names: Sequence[str]) -> dict[str, int]:
        return {name: self._settings.token_price(name) for name in model_names}

    @property
    def backtest_multiplier(self) -> int:
        return self._settings.backtest_cuts

    @property
    def max_per_request(self) -> int:
        return self._settings.token_max_per_request

    # ---- состояние квоты ----

    def usage(self, db: Session, subject: str) -> TokenUsage:
        day_start = self._day_start()
        return TokenUsage(
            subject=subject,
            limit=self._limit_for(db, subject),
            used=self._used(db, day_start, subject),
            resets_at=day_start + timedelta(days=1),
        )

    def set_daily_limit(self, db: Session, subject: str, daily_limit: int | None) -> TokenUsage:
        """Задаёт персональный лимит. None возвращает лимит по умолчанию, 0 запрещает использование."""
        if daily_limit is not None and daily_limit < 0:
            raise ValueError("Лимит не может быть отрицательным")
        account = db.get(TokenAccount, subject)
        if account is None:
            account = TokenAccount(subject=subject, daily_limit=daily_limit)
            db.add(account)
        else:
            account.daily_limit = daily_limit
        db.commit()
        return self.usage(db, subject)

    # ---- списание ----

    def reserve(
        self,
        db: Session,
        subject: str,
        operation: Operation,
        cost: int,
        details: Mapping[str, Any] | None = None,
    ) -> TokenReceipt:
        """Проверяет лимиты и списывает токены до выполнения запроса."""
        if cost > self._settings.token_max_per_request:
            raise TokenRequestTooLargeError(
                f"Запрос стоит {cost} токенов, а за один раз можно не больше "
                f"{self._settings.token_max_per_request}. Выберите меньше моделей или более лёгкую операцию"
            )

        with self._lock:
            now = self._clock()
            day_start = self._day_start(now)
            resets_at = day_start + timedelta(days=1)
            retry_after = int((resets_at - now).total_seconds())

            limit = self._limit_for(db, subject)
            used = self._used(db, day_start, subject)
            if used + cost > limit:
                raise TokenLimitExceededError(
                    f"Суточный лимит токенов исчерпан: доступно {max(limit - used, 0)} из {limit}, "
                    f"запрос стоит {cost}. Лимит обновится в {resets_at:%H:%M} UTC",
                    retry_after,
                )

            global_limit = self._settings.token_global_daily_limit
            if global_limit is not None and self._used(db, day_start, None) + cost > global_limit:
                raise TokenLimitExceededError(
                    "Общий суточный лимит токенов сервиса исчерпан. "
                    f"Попробуйте после {resets_at:%H:%M} UTC",
                    retry_after,
                )

            entry = TokenLedger(
                subject=subject,
                operation=operation,
                tokens=cost,
                status=RESERVED,
                details_json=json.dumps(details or {}, ensure_ascii=False),
                created_at=now,
            )
            db.add(entry)
            try:
                db.commit()
            except SQLAlchemyError:
                db.rollback()
                raise
            entry_id = int(entry.id)

        return TokenReceipt(
            entry_id=entry_id,
            cost=cost,
            usage=TokenUsage(subject=subject, limit=limit, used=used + cost, resets_at=resets_at),
        )

    def settle(self, db: Session, receipt: TokenReceipt) -> None:
        """Отмечает запрос выполненным. Токены уже учтены, поэтому сбой записи не ломает ответ."""
        self._set_status(db, receipt, COMMITTED)

    def refund(self, db: Session, receipt: TokenReceipt) -> None:
        """Возвращает токены за запрос, который не дал результата."""
        self._set_status(db, receipt, REFUNDED)

    @contextmanager
    def charge(
        self,
        db: Session,
        subject: str,
        operation: Operation,
        cost: int,
        details: Mapping[str, Any] | None = None,
    ) -> Iterator[TokenReceipt | None]:
        """Списывает токены на время выполнения блока и возвращает их, если блок упал.

        При выключенных токенах ничего не делает и отдаёт None.
        """
        if not self.enabled:
            yield None
            return
        receipt = self.reserve(db, subject, operation, cost, details)
        try:
            yield receipt
        except BaseException:
            self.refund(db, receipt)
            raise
        self.settle(db, receipt)

    # ---- внутреннее ----

    def _day_start(self, now: datetime | None = None) -> datetime:
        return (now or self._clock()).replace(hour=0, minute=0, second=0, microsecond=0)

    def _limit_for(self, db: Session, subject: str) -> int:
        account = db.get(TokenAccount, subject)
        if account is not None and account.daily_limit is not None:
            return int(account.daily_limit)
        return self._settings.token_daily_limit

    @staticmethod
    def _used(db: Session, since: datetime, subject: str | None) -> int:
        query = db.query(func.coalesce(func.sum(TokenLedger.tokens), 0)).filter(
            TokenLedger.created_at >= since,
            TokenLedger.status != REFUNDED,
        )
        if subject is not None:
            query = query.filter(TokenLedger.subject == subject)
        return int(query.scalar() or 0)

    @staticmethod
    def _set_status(db: Session, receipt: TokenReceipt, status: str) -> None:
        try:
            # Сначала сбрасываем незавершённую транзакцию: запрос мог упасть посреди записи.
            db.rollback()
            db.query(TokenLedger).filter(
                TokenLedger.id == receipt.entry_id,
                TokenLedger.status == RESERVED,
            ).update({"status": status}, synchronize_session=False)
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            # Запись осталась в статусе reserved: она по-прежнему учитывается в квоте, то есть
            # сбой ошибается в сторону экономии. Подменять им исходную ошибку запроса нельзя.
            logger.exception("Не удалось перевести запись журнала токенов %s в «%s»", receipt.entry_id, status)

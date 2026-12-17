"""Доменные ошибки. Сервис бросает их, а слой API превращает в HTTP-ответы (api/error_handlers.py)."""

from collections.abc import Mapping
from types import MappingProxyType


class StockServerError(Exception):
    """Базовая ошибка приложения. status_code — HTTP-статус, который увидит клиент."""

    status_code = 500
    headers: Mapping[str, str] = MappingProxyType({})  # доп. заголовки ответа, например Retry-After


class TickerNotFoundError(StockServerError):
    """У источника котировок нет данных по тикеру."""

    status_code = 404


class UnknownModelError(StockServerError):
    """Запрошена модель, которой нет в реестре."""

    status_code = 422


class InsufficientHistoryError(StockServerError):
    """Истории слишком мало для бэктеста."""

    status_code = 422


class ModelUnavailableError(StockServerError):
    """Модель зарегистрирована, но её зависимости не установлены."""

    status_code = 503


class DataSourceError(StockServerError):
    """Источник котировок недоступен или вернул ошибку."""

    status_code = 502


class ModelFailureError(StockServerError):
    """Модель вернула некорректный результат (например, NaN)."""

    status_code = 500


class TokenRequestTooLargeError(StockServerError):
    """Один запрос стоит больше внутренних токенов, чем разрешено за раз."""

    status_code = 422


class TokenLimitExceededError(StockServerError):
    """Суточный лимит внутренних токенов исчерпан."""

    status_code = 429

    def __init__(self, message: str, retry_after_seconds: int) -> None:
        super().__init__(message)
        self.headers = MappingProxyType({"Retry-After": str(max(1, retry_after_seconds))})

"""Сборка приложения. create_app() подключает зависимости; uvicorn запускает переменную `app`."""

from __future__ import annotations

import inspect
from collections.abc import Mapping

from fastapi import FastAPI

from . import __version__
from .api.error_handlers import register_error_handlers
from .api.routes import router
from .config import Settings
from .data.base import PriceProvider
from .data.cache import CachedPriceProvider
from .data.synthetic_provider import SyntheticProvider
from .data.yfinance_provider import YFinanceProvider
from .forecasting.base import ForecastModel
from .forecasting.registry import build_registry
from .services.forecast_service import ForecastService


def build_provider(settings: Settings) -> PriceProvider:
    if settings.data_source == "yfinance":
        return YFinanceProvider()
    if settings.data_source == "synthetic":
        return SyntheticProvider()
    raise ValueError(f"Неизвестный источник данных SP_DATA_SOURCE={settings.data_source!r}")


def _fastapi_options() -> dict:
    """Параметры FastAPI, которые зависят от версии библиотеки.

    FastAPI 0.165+ включает встроенную телеметрию OpenTelemetry. Проекту она не нужна, а в связке
    FastAPI 0.165.1 и opentelemetry-api 1.46.0 она ломала каждый запрос ответом 500.
    Поэтому телеметрия выключается, если эта версия FastAPI поддерживает такой параметр.
    """
    if "telemetry" in inspect.signature(FastAPI.__init__).parameters:
        return {"telemetry": {"tracing": False, "metrics": False, "logs": False}}
    return {}


def create_app(
    settings: Settings | None = None,
    provider: PriceProvider | None = None,
    models: Mapping[str, ForecastModel] | None = None,
) -> FastAPI:
    """Собрать приложение. Аргументы позволяют подменить источник и модели (тесты, другие окружения)."""
    settings = settings or Settings.from_env()
    source = CachedPriceProvider(provider or build_provider(settings), ttl_seconds=settings.cache_ttl_seconds)
    registry = dict(models) if models is not None else build_registry(settings)

    app = FastAPI(
        title="Stock Predictor API",
        version=__version__,
        description="Прогнозирование цен закрытия акций: прогнозы, бэктест и справочники моделей.",
        **_fastapi_options(),
    )
    app.state.settings = settings
    app.state.service = ForecastService(provider=source, models=registry, settings=settings)
    app.include_router(router)
    register_error_handlers(app)
    return app


app = create_app()

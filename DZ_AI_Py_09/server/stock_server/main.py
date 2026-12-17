
from __future__ import annotations

import inspect
from collections.abc import Mapping

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
from .services.token_budget import TokenBudget
from .admin.database import create_tables
from .admin.routes import router as admin_router
from .admin.assignment_routes import router as assignment_router
from .admin.forecast_routes import router as experiment_forecast_router
from .admin.analytics_routes import router as analytics_router
from .admin.token_routes import router as token_admin_router


def build_provider(settings: Settings) -> PriceProvider:
    if settings.data_source == "yfinance":
        return YFinanceProvider()
    if settings.data_source == "synthetic":
        return SyntheticProvider()
    raise ValueError(f"Неизвестный источник данных SP_DATA_SOURCE={settings.data_source!r}")


def _fastapi_options() -> dict:
    if "telemetry" in inspect.signature(FastAPI.__init__).parameters:
        return {"telemetry": {"tracing": False, "metrics": False, "logs": False}}
    return {}


def create_app(
    settings: Settings | None = None,
    provider: PriceProvider | None = None,
    models: Mapping[str, ForecastModel] | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    source = CachedPriceProvider(provider or build_provider(settings), ttl_seconds=settings.cache_ttl_seconds)
    registry = dict(models) if models is not None else build_registry(settings)

    app = FastAPI(
        title="Stock Predictor API",
        version=__version__,
        description="Прогнозирование цен закрытия акций: прогнозы, бэктест и справочники моделей.",
        **_fastapi_options(),
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type"],
            expose_headers=["X-Tokens-Charged", "X-Tokens-Remaining", "X-Tokens-Limit", "Retry-After"],
        )
    app.state.settings = settings
    app.state.service = ForecastService(provider=source, models=registry, settings=settings)
    app.state.token_budget = TokenBudget(settings)
    app.include_router(router)
    app.include_router(admin_router)
    app.include_router(assignment_router)
    app.include_router(experiment_forecast_router)
    app.include_router(analytics_router)
    app.include_router(token_admin_router)
    create_tables()
    register_error_handlers(app)
    return app


app = create_app()

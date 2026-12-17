"""Настройки сервера. Читаются из переменных окружения SP_* (полный список — в README)."""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_TICKERS = ("AAPL", "MSFT", "NVDA")
DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")  # dev-сервер Vite
# Цена одного прогноза моделью во внутренних токенах. Chronos тяжелее Naive, поэтому дороже.
DEFAULT_TOKEN_PRICES = (("Naive", 1), ("Chronos-Bolt", 5))


def _str(name: str, default: str) -> str:
    return os.environ.get(name, default).strip()


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    return int(raw) if raw else default


def _optional_int(name: str, default: int | None) -> int | None:
    """Пустое значение — «не задано» (default); 0 — осмысленное значение и сохраняется."""
    raw = os.environ.get(name, "").strip()
    return int(raw) if raw else default


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} должна быть true/false, получено {raw!r}")


def _token_prices(name: str, default: tuple[tuple[str, int], ...]) -> tuple[tuple[str, int], ...]:
    """Разбирает «Naive=1,Chronos-Bolt=5» в пары (модель, цена)."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    prices: list[tuple[str, int]] = []
    for item in raw.split(","):
        model, sep, price = item.partition("=")
        if not sep or not model.strip():
            raise ValueError(f"{name}: ожидается «Модель=цена», получено {item!r}")
        prices.append((model.strip(), int(price)))
    return tuple(prices)


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8000
    data_source: str = "yfinance"  # yfinance | synthetic
    tickers: tuple[str, ...] = DEFAULT_TICKERS
    history_years: int = 3
    cache_ttl_seconds: int = 6 * 60 * 60
    chronos_model_id: str = "amazon/chronos-bolt-small"
    chronos_device: str = "cpu"
    backtest_cuts: int = 7
    backtest_step: int = 5
    cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS  # адреса веб-клиента; пусто — CORS выключен
    # Внутренние токены: единица учёта нагрузки на сервер (не путать с токенами LLM).
    tokens_enabled: bool = True
    token_prices: tuple[tuple[str, int], ...] = DEFAULT_TOKEN_PRICES  # цена прогноза одной моделью
    token_default_price: int = 1  # цена модели, которой нет в token_prices
    token_daily_limit: int = 200  # суточная квота одного участника (или IP, если участника нет)
    token_max_per_request: int = 50  # потолок стоимости одного запроса
    token_global_daily_limit: int | None = None  # общий суточный потолок на всех; None — без ограничения

    def __post_init__(self) -> None:
        prices = [price for _, price in self.token_prices]
        numbers = (
            self.token_default_price,
            self.token_daily_limit,
            self.token_max_per_request,
            *prices,
        )
        if any(n < 0 for n in numbers) or (
            self.token_global_daily_limit is not None and self.token_global_daily_limit < 0
        ):
            raise ValueError("Цены и лимиты токенов не могут быть отрицательными")

    def token_price(self, model_name: str) -> int:
        """Цена прогноза выбранной моделью; для неизвестной модели — цена по умолчанию."""
        return dict(self.token_prices).get(model_name, self.token_default_price)

    @classmethod
    def from_env(cls) -> "Settings":
        raw_tickers = os.environ.get("SP_TICKERS", ",".join(DEFAULT_TICKERS))
        tickers = tuple(t.strip().upper() for t in raw_tickers.split(",") if t.strip())
        raw_origins = os.environ.get("SP_CORS_ORIGINS")
        if raw_origins is None:
            cors_origins = DEFAULT_CORS_ORIGINS
        else:
            cors_origins = tuple(o.strip().rstrip("/") for o in raw_origins.split(",") if o.strip())
        return cls(
            host=_str("SP_HOST", "127.0.0.1"),
            port=_int("SP_PORT", 8000),
            data_source=_str("SP_DATA_SOURCE", "yfinance"),
            tickers=tickers or DEFAULT_TICKERS,
            history_years=_int("SP_HISTORY_YEARS", 3),
            cache_ttl_seconds=_int("SP_CACHE_TTL", 6 * 60 * 60),
            chronos_model_id=_str("SP_CHRONOS_MODEL", "amazon/chronos-bolt-small"),
            chronos_device=_str("SP_CHRONOS_DEVICE", "cpu"),
            backtest_cuts=_int("SP_BACKTEST_CUTS", 7),
            backtest_step=_int("SP_BACKTEST_STEP", 5),
            cors_origins=cors_origins,
            tokens_enabled=_bool("SP_TOKENS_ENABLED", True),
            token_prices=_token_prices("SP_TOKEN_PRICES", DEFAULT_TOKEN_PRICES),
            token_default_price=_int("SP_TOKEN_DEFAULT_PRICE", 1),
            token_daily_limit=_int("SP_TOKEN_DAILY_LIMIT", 200),
            token_max_per_request=_int("SP_TOKEN_MAX_PER_REQUEST", 50),
            token_global_daily_limit=_optional_int("SP_TOKEN_GLOBAL_DAILY_LIMIT", None),
        )

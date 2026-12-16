"""Настройки сервера. Читаются из переменных окружения SP_* (полный список — в README)."""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_TICKERS = ("AAPL", "MSFT", "NVDA")
DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")  # dev-сервер Vite


def _str(name: str, default: str) -> str:
    return os.environ.get(name, default).strip()


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    return int(raw) if raw else default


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
        )

"""Графики прогноза. Бывший grafic.py: теперь рисует клиент по данным, которые прислал сервер.

Рисование через класс Figure без pyplot: не нужен графический бэкенд, работает и без экрана.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from .schemas import ModelForecast

C_HIST, C_MA, C_FC = "#1f77b4", "#ff7f0e", "#d62728"
C_UP, C_DOWN = "#2ca02c", "#d62728"


def plot_forecast(
    ticker: str,
    history: pd.Series,
    forecast_dates: pd.DatetimeIndex,
    forecast: ModelForecast,
    horizon: int,
    path: Path,
) -> Path:
    """Три панели: история с MA20 и резкими движениями; прогноз с полосой; совмещённый вид."""
    hist_dates = history.index
    hist_vals = history.to_numpy(dtype=float)
    last_price = float(hist_vals[-1])
    ma20 = history.rolling(20).mean()
    ret5 = history.pct_change(5) * 100
    ups, downs = history[ret5 >= 3], history[ret5 <= -3]

    med = np.asarray(forecast.median, dtype=float)
    has_band = forecast.q10 is not None and forecast.q90 is not None
    q10 = np.asarray(forecast.q10, dtype=float) if has_band else None
    q90 = np.asarray(forecast.q90, dtype=float) if has_band else None
    change_pct = (med[-1] - last_price) / last_price * 100

    fig = Figure(figsize=(13, 13))
    axes = fig.subplots(3, 1, gridspec_kw={"hspace": 0.45})
    fig.suptitle(
        f"AI Stock Predictor — {ticker} ({forecast.model}, прогноз на {horizon} торговых дней)",
        fontsize=14,
        fontweight="bold",
    )

    ax = axes[0]
    ax.plot(hist_dates, hist_vals, color=C_HIST, lw=1.4, label="Цена закрытия (Close)")
    ax.plot(hist_dates, ma20.values, color=C_MA, lw=1, ls="--", label="MA 20")
    ax.scatter(ups.index, ups.values, marker="^", color=C_UP, s=40, zorder=3, label="Рост за 5 дн. ≥ +3%")
    ax.scatter(downs.index, downs.values, marker="v", color=C_DOWN, s=40, zorder=3, label="Падение за 5 дн. ≤ −3%")
    ax.set_title("1. Историческая динамика цены")

    ax = axes[1]
    ax.plot(hist_dates[-30:], hist_vals[-30:], color=C_HIST, lw=1.5, label="Факт (последние 30 дн.)")
    ax.plot(forecast_dates, med, color=C_FC, lw=2, ls="--", marker="o", ms=4, label=f"Прогноз ({forecast.model})")
    if has_band:
        ax.fill_between(forecast_dates, q10, q90, color=C_FC, alpha=0.15, label="Интервал 10–90%")
    ax.axvline(hist_dates[-1], color="black", ls="--", lw=1.5, label="Граница прогноза")
    ax.annotate(
        f"{med[-1]:.2f} ({change_pct:+.2f}%)",
        xy=(forecast_dates[-1], med[-1]),
        xytext=(-10, 12),
        textcoords="offset points",
        ha="right",
        fontsize=9,
        bbox=dict(boxstyle="round", fc="white", ec="gray"),
    )
    ax.set_title(f"2. Прогнозируемая цена закрытия на {horizon} торговых дней")

    ax = axes[2]
    ax.plot(hist_dates, hist_vals, color=C_HIST, lw=1.2, label="Фактическая цена (история)")
    ax.plot(forecast_dates, med, color=C_FC, lw=2, marker="o", ms=3, label="Прогноз модели")
    if has_band:
        ax.fill_between(forecast_dates, q10, q90, color=C_FC, alpha=0.12, label="Диапазон прогноза")
    ax.axvline(hist_dates[-1], color="black", ls="--", lw=1.8, label="Граница: история / прогноз")
    ax.set_title("3. Совместный график: история и прогноз")

    for ax in axes:
        ax.set_ylabel("Цена, USD")
        ax.grid(alpha=0.3)
        ax.legend(loc="upper left", fontsize=9)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.tick_params(axis="x", labelrotation=30)
    axes[-1].set_xlabel("Дата")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    return path

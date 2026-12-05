"""Консольный клиент.

Два режима:
  • диалог: параметры, которые не заданы флагами, программа спрашивает сама (как в прежней версии);
  • --no-prompt: вопросов не задаётся, недостающие значения берутся по умолчанию.

Примеры:
    python -m stock_client
    python -m stock_client --ticker NVDA --horizon 30 --models 1,2
    python -m stock_client --ticker AAPL --ticker MSFT --horizon 5 --no-prompt
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from .api import ApiError, StockApiClient
from .charts import plot_forecast
from .exporter import ResultsCollector
from .schemas import ForecastResult, ModelForecast, ModelInfo

HORIZONS = (5, 10, 30)


class UserInputError(Exception):
    """Ошибка в параметрах или во вводе пользователя."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stock_client", description="Клиент сервиса прогнозирования цен акций")
    parser.add_argument(
        "--server",
        default=os.environ.get("SP_SERVER_URL", "http://127.0.0.1:8000"),
        help="адрес сервера (по умолчанию $SP_SERVER_URL или http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--ticker",
        action="append",
        help="тикер; флаг можно повторять. По умолчанию — все компании сервера",
    )
    parser.add_argument("--horizon", type=int, choices=HORIZONS, help="горизонт в торговых днях: 5, 10 или 30")
    parser.add_argument("--models", help="номера или названия моделей через запятую; по умолчанию — все доступные")
    parser.add_argument("--output-dir", type=Path, default=Path("."), help="куда писать папки charts/ и results/")
    parser.add_argument("--no-charts", action="store_true", help="не строить графики")
    parser.add_argument(
        "--no-prompt",
        action="store_true",
        help="не задавать вопросов: недостающие значения берутся по умолчанию",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        with StockApiClient(args.server) as api:
            return run(args, api)
    except UserInputError as exc:
        print(f"Ошибка ввода: {exc}", file=sys.stderr)
        return 2
    except ApiError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nПрервано пользователем", file=sys.stderr)
        return 130


def run(args: argparse.Namespace, api: StockApiClient) -> int:
    prompt = not args.no_prompt
    catalog = api.models()
    tickers = _pick_tickers(args, api, prompt)
    horizon = _pick_horizon(args, prompt)
    model_names = _pick_models(args, catalog, prompt)

    output_dir = Path(args.output_dir)
    collector = ResultsCollector()
    failed = 0
    for ticker in tickers:
        try:
            forecast = api.forecast(ticker, horizon, model_names)
            report = api.backtest(ticker, horizon, model_names)
        except ApiError as exc:
            print(f"[{ticker}] Ошибка: {exc}", file=sys.stderr)
            failed += 1
            continue
        for mf in forecast.forecasts:
            print_forecast_table(forecast, mf)
        collector.add_forecast(forecast)
        collector.add_backtest(report)
        if not args.no_charts:
            draw_charts(forecast, output_dir / "charts")

    if collector.is_empty():
        print("Ничего не сохранено: ни для одной компании не получен результат.", file=sys.stderr)
        return 1
    predictions_path, comparison_path = collector.write(output_dir / "results")
    print(f"\nГотово: графики — {output_dir / 'charts'}; таблицы — {predictions_path}, {comparison_path.name}")
    return 1 if failed else 0


# --- выбор параметров ---


def _ask(question: str) -> str:
    try:
        return input(question)
    except EOFError as exc:
        raise UserInputError("нет входных данных; укажите параметры флагами или добавьте --no-prompt") from exc


def _pick_tickers(args: argparse.Namespace, api: StockApiClient, prompt: bool) -> list[str]:
    if args.ticker:
        return [t.strip().upper() for t in args.ticker if t.strip()]
    defaults = api.tickers()
    if not prompt:
        return defaults
    raw = _ask(f"Компания {defaults} (Enter — все): ").strip().upper()
    return [raw] if raw else defaults


def _pick_horizon(args: argparse.Namespace, prompt: bool) -> int:
    if args.horizon is not None:
        return args.horizon
    if not prompt:
        raise UserInputError("не задан горизонт: укажите --horizon 5, 10 или 30")
    raw = _ask("Горизонт: 5, 10 или 30 торговых дней: ").strip()
    if not raw.isdigit() or int(raw) not in HORIZONS:
        raise UserInputError("допустимо только 5, 10 или 30")
    return int(raw)


def _pick_models(args: argparse.Namespace, catalog: list[ModelInfo], prompt: bool) -> list[str]:
    if args.models is not None:
        return resolve_model_tokens(args.models.split(","), catalog)
    if not prompt:
        return []  # пустой список: сервер использует все доступные модели
    print("Доступные модели:")
    for i, model in enumerate(catalog, 1):
        note = "" if model.available else "  (недоступна на сервере)"
        print(f"  {i} — {model.name}{note}")
    raw = _ask("Номера через запятую (Enter — все доступные): ").strip()
    return resolve_model_tokens(raw.split(","), catalog) if raw else []


def resolve_model_tokens(tokens: Sequence[str], catalog: Sequence[ModelInfo]) -> list[str]:
    """Превращает номера («1,2») или названия («naive») в названия моделей без повторов."""
    by_name = {m.name.lower(): m for m in catalog}
    names: list[str] = []
    for raw in tokens:
        token = raw.strip()
        if not token:
            continue
        if token.isdigit():
            index = int(token)
            if not 1 <= index <= len(catalog):
                raise UserInputError(f"нет модели с номером «{token}»")
            model = catalog[index - 1]
        else:
            model = by_name.get(token.lower())
            if model is None:
                known = ", ".join(m.name for m in catalog)
                raise UserInputError(f"нет модели «{token}». Доступны: {known}")
        if not model.available:
            raise UserInputError(f"модель «{model.name}» недоступна на сервере (не установлены её зависимости)")
        if model.name not in names:
            names.append(model.name)
    if not names:
        raise UserInputError("не выбрано ни одной модели")
    return names


# --- вывод ---


def print_forecast_table(forecast: ForecastResult, mf: ModelForecast) -> None:
    table = pd.DataFrame({"Дата": pd.to_datetime(forecast.forecast_dates), "Прогноз": mf.median})
    table["Изменение"] = table["Прогноз"] - forecast.last_price
    table["Изменение, %"] = table["Изменение"] / forecast.last_price * 100
    table = table.round({"Прогноз": 2, "Изменение": 2, "Изменение, %": 2})
    print(f"\n{forecast.ticker} · {mf.model}\n{table.to_string(index=False)}")


def draw_charts(forecast: ForecastResult, charts_dir: Path) -> None:
    history = pd.Series(
        forecast.history_close,
        index=pd.to_datetime(forecast.history_dates),
        name="Close",
    )
    dates = pd.DatetimeIndex(pd.to_datetime(forecast.forecast_dates))
    for mf in forecast.forecasts:
        filename = f"{forecast.ticker}_{mf.model}_{forecast.horizon}d.png"
        plot_forecast(forecast.ticker, history, dates, mf, forecast.horizon, charts_dir / filename)

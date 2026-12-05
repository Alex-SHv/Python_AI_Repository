import json

import httpx
import pandas as pd

MODELS_JSON = {
    "models": [
        {"name": "Naive", "description": "наивная", "has_quantiles": False, "available": True},
        {"name": "Chronos-Bolt", "description": "chronos", "has_quantiles": True, "available": False},
    ]
}


def forecast_payload(horizon: int = 5, ticker: str = "NVDA") -> dict:
    hist = pd.bdate_range(end="2026-11-25", periods=60)
    closes = [140.0 + 0.15 * i for i in range(len(hist))]
    fdates = pd.bdate_range(start="2026-11-27", periods=horizon)
    last = round(closes[-1], 2)
    return {
        "ticker": ticker,
        "horizon": horizon,
        "last_date": "2026-11-25",
        "last_price": last,
        "history_dates": [d.strftime("%Y-%m-%d") for d in hist],
        "history_close": closes,
        "forecast_dates": [d.strftime("%Y-%m-%d") for d in fdates],
        "forecasts": [{"model": "Naive", "median": [last] * horizon, "q10": None, "q90": None}],
    }


def backtest_payload(horizon: int = 5, ticker: str = "NVDA") -> dict:
    point = {
        "made_on": "2026-11-20",
        "made_on_price": 150.0,
        "forecast_date": "2026-11-23",
        "predicted": 151.0,
        "actual": 149.0,
        "abs_error": 2.0,
    }
    return {
        "ticker": ticker,
        "horizon": horizon,
        "results": [
            {
                "model": "Naive",
                "metrics": {"mae": 2.0, "rmse": 2.0, "mape": 1.3, "sec_per_forecast": 0.0001},
                "points": [dict(point) for _ in range(7 * horizon)],
            }
        ],
    }


def fake_server(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/models"):
        return httpx.Response(200, json=MODELS_JSON)
    if path.endswith("/tickers"):
        return httpx.Response(200, json={"tickers": ["NVDA"]})
    body = json.loads(request.read())
    if path.endswith("/forecasts"):
        return httpx.Response(200, json=forecast_payload(body["horizon"], body["ticker"]))
    return httpx.Response(200, json=backtest_payload(body["horizon"], body["ticker"]))

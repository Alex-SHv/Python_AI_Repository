import pytest

from stock_server.forecasting.chronos import ChronosBoltModel

from helpers import LAST_DAY, RejectingProvider, ShortHistoryProvider

CHRONOS_READY = ChronosBoltModel().is_available()


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["data_source"] == "synthetic"


def test_models_catalog(client):
    models = {m["name"]: m for m in client.get("/api/v1/models").json()["models"]}
    assert set(models) == {"Naive", "Chronos-Bolt"}
    assert models["Naive"]["available"] is True
    assert models["Naive"]["has_quantiles"] is False
    assert models["Chronos-Bolt"]["has_quantiles"] is True
    assert models["Chronos-Bolt"]["available"] is CHRONOS_READY


def test_default_tickers(client):
    assert client.get("/api/v1/tickers").json() == {"tickers": ["AAPL", "MSFT", "NVDA"]}


def test_forecast_shape_and_trading_calendar(client):
    response = client.post("/api/v1/forecasts", json={"ticker": "nvda", "horizon": 5, "models": ["Naive"]})
    assert response.status_code == 200
    body = response.json()
    assert body["ticker"] == "NVDA"
    assert body["last_date"] == LAST_DAY
    assert len(body["history_dates"]) == len(body["history_close"]) > 700
    assert body["forecast_dates"][:3] == ["2026-11-27", "2026-11-30", "2026-12-01"]
    [forecast] = body["forecasts"]
    assert forecast["model"] == "Naive"
    assert len(forecast["median"]) == 5
    assert forecast["q10"] is None and forecast["q90"] is None
    assert all(value == body["last_price"] for value in forecast["median"])


def test_forecast_without_models_uses_only_available_ones(client):
    response = client.post("/api/v1/forecasts", json={"ticker": "AAPL", "horizon": 10})
    assert response.status_code == 200
    body = response.json()
    names = [f["model"] for f in body["forecasts"]]
    assert "Naive" in names
    assert all(len(f["median"]) == 10 for f in body["forecasts"])
    if not CHRONOS_READY:
        assert names == ["Naive"]


def test_invalid_horizon_rejected(client):
    response = client.post("/api/v1/forecasts", json={"ticker": "NVDA", "horizon": 7})
    assert response.status_code == 422


def test_unknown_model_rejected(client):
    response = client.post("/api/v1/forecasts", json={"ticker": "NVDA", "horizon": 5, "models": ["Magic"]})
    assert response.status_code == 422
    assert "Magic" in response.json()["detail"]


def test_malformed_ticker_rejected(client):
    response = client.post("/api/v1/forecasts", json={"ticker": "NV DA!", "horizon": 5})
    assert response.status_code == 422


def test_unknown_ticker_returns_404(client_for):
    with client_for(RejectingProvider(end_date=LAST_DAY)) as test_client:
        response = test_client.post("/api/v1/forecasts", json={"ticker": "NOPE", "horizon": 5})
    assert response.status_code == 404
    assert "NOPE" in response.json()["detail"]


def test_backtest_points_and_metrics(client):
    response = client.post("/api/v1/backtests", json={"ticker": "MSFT", "horizon": 5, "models": ["Naive"]})
    assert response.status_code == 200
    [result] = response.json()["results"]
    assert result["model"] == "Naive"
    assert len(result["points"]) == 7 * 5
    metrics = result["metrics"]
    assert 0 <= metrics["mae"] <= metrics["rmse"]
    assert metrics["mape"] >= 0
    for point in result["points"]:
        assert point["forecast_date"] > point["made_on"]
        assert point["abs_error"] == pytest.approx(abs(point["predicted"] - point["actual"]))


def test_short_history_gives_422_for_backtest(client_for):
    with client_for(ShortHistoryProvider(end_date=LAST_DAY)) as test_client:
        response = test_client.post("/api/v1/backtests", json={"ticker": "AAPL", "horizon": 5, "models": ["Naive"]})
        forecast = test_client.post("/api/v1/forecasts", json={"ticker": "AAPL", "horizon": 5, "models": ["Naive"]})
    assert response.status_code == 422
    assert "точек" in response.json()["detail"]
    assert forecast.status_code == 200


def test_explicit_unavailable_model_gives_503(client):
    if CHRONOS_READY:
        pytest.skip("Chronos установлен: недоступность здесь не проверяется")
    response = client.post("/api/v1/forecasts", json={"ticker": "AAPL", "horizon": 5, "models": ["Chronos-Bolt"]})
    assert response.status_code == 503


def test_cors_allows_web_client_origin(client):
    origin = "http://localhost:5173"
    preflight = client.options(
        "/api/v1/forecasts",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == origin

    response = client.get("/api/v1/health", headers={"Origin": origin})
    assert response.headers["access-control-allow-origin"] == origin


def test_cors_rejects_unknown_origin(client):
    response = client.get("/api/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers

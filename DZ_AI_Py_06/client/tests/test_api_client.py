import json

import httpx
import pytest

from stock_client.api import ApiError, StockApiClient

from payloads import forecast_payload


def make_client(handler) -> StockApiClient:
    return StockApiClient("http://testserver", transport=httpx.MockTransport(handler))


def test_forecast_is_sent_correctly_and_parsed_into_typed_object():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.read())
        return httpx.Response(200, json=forecast_payload(5))

    with make_client(handler) as api:
        result = api.forecast("NVDA", 5, ["Naive"])

    assert seen["path"] == "/api/v1/forecasts"
    assert seen["body"] == {"ticker": "NVDA", "horizon": 5, "models": ["Naive"]}
    assert result.forecasts[0].model == "Naive"
    assert len(result.forecast_dates) == 5
    assert result.last_date.isoformat() == "2026-11-25"


def test_server_error_becomes_api_error_with_detail():
    def handler(request):
        return httpx.Response(404, json={"detail": "Нет данных для тикера NOPE"})

    with make_client(handler) as api:
        with pytest.raises(ApiError) as info:
            api.forecast("NOPE", 5)
    assert info.value.status_code == 404
    assert "NOPE" in str(info.value)


def test_validation_errors_are_made_readable():
    def handler(request):
        return httpx.Response(
            422,
            json={"detail": [{"loc": ["body", "horizon"], "msg": "Input should be 5, 10 or 30"}]},
        )

    with make_client(handler) as api:
        with pytest.raises(ApiError) as info:
            api.forecast("NVDA", 7)
    assert "horizon" in str(info.value)
    assert "5, 10 or 30" in str(info.value)


def test_unreachable_server_is_reported_as_api_error():
    def handler(request):
        raise httpx.ConnectError("connection refused", request=request)

    with make_client(handler) as api:
        with pytest.raises(ApiError, match="недоступен"):
            api.health()


def test_models_and_tickers_are_parsed():
    def handler(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"models": [
                {"name": "Naive", "description": "d", "has_quantiles": False, "available": True}
            ]})
        return httpx.Response(200, json={"tickers": ["AAPL", "MSFT"]})

    with make_client(handler) as api:
        assert api.models()[0].name == "Naive"
        assert api.tickers() == ["AAPL", "MSFT"]

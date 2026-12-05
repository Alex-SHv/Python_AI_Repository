"""HTTP-клиент к серверу Stock Predictor.

Сетевые детали и разбор ошибок сосредоточены здесь. Остальной клиент работает с объектами,
а не с HTTP-ответами.
"""

from __future__ import annotations

from collections.abc import Iterable

import httpx

from .schemas import BacktestReport, ForecastResult, HealthInfo, ModelInfo

API_PREFIX = "/api/v1"


class ApiError(Exception):
    """Сервер недоступен или вернул ошибку."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class StockApiClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        timeout: float = 120.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._http = httpx.Client(
            base_url=self._base_url + API_PREFIX,
            timeout=timeout,
            transport=transport,
        )

    def __enter__(self) -> "StockApiClient":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    # --- справочники ---

    def health(self) -> HealthInfo:
        return HealthInfo.model_validate(self._request("GET", "/health"))

    def models(self) -> list[ModelInfo]:
        return [ModelInfo.model_validate(m) for m in self._request("GET", "/models")["models"]]

    def tickers(self) -> list[str]:
        return list(self._request("GET", "/tickers")["tickers"])

    # --- расчёты ---

    def forecast(self, ticker: str, horizon: int, models: Iterable[str] = ()) -> ForecastResult:
        payload = {"ticker": ticker, "horizon": horizon, "models": list(models)}
        return ForecastResult.model_validate(self._request("POST", "/forecasts", json=payload))

    def backtest(self, ticker: str, horizon: int, models: Iterable[str] = ()) -> BacktestReport:
        payload = {"ticker": ticker, "horizon": horizon, "models": list(models)}
        return BacktestReport.model_validate(self._request("POST", "/backtests", json=payload))

    # --- внутреннее ---

    def _request(self, method: str, path: str, json: dict | None = None) -> dict:
        try:
            response = self._http.request(method, path, json=json)
        except httpx.TransportError as exc:
            raise ApiError(f"сервер недоступен ({self._base_url}): {exc}") from exc
        if response.status_code >= 400:
            raise ApiError(_error_message(response), status_code=response.status_code)
        try:
            return response.json()
        except ValueError as exc:
            raise ApiError("сервер вернул ответ, который не является JSON") from exc


def _error_message(response: httpx.Response) -> str:
    try:
        detail = response.json().get("detail", response.text)
    except (ValueError, AttributeError):
        return f"HTTP {response.status_code}: {response.text[:200]}"
    if isinstance(detail, list):  # ошибки валидации FastAPI: [{"loc": [...], "msg": "..."}]
        return "; ".join(
            f"{'.'.join(str(part) for part in err.get('loc', []))}: {err.get('msg', '')}" for err in detail
        )
    return str(detail)

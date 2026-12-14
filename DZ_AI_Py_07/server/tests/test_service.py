import numpy as np
import pytest

from stock_server.config import Settings
from stock_server.data.synthetic_provider import SyntheticProvider
from stock_server.errors import ModelUnavailableError, UnknownModelError
from stock_server.forecasting.base import Forecast, ForecastModel
from stock_server.services.forecast_service import ForecastService


class RecordingModel(ForecastModel):
    name = "Recording"
    description = "тестовая модель, запоминает порядок вызовов"
    has_quantiles = False

    def __init__(self) -> None:
        self.events: list[str] = []

    def warmup(self) -> None:
        self.events.append("warmup")

    def predict(self, values, horizon):
        self.events.append("predict")
        return Forecast(median=np.full(horizon, float(values[-1])))


class UnavailableModel(RecordingModel):
    name = "Unavailable"

    def is_available(self) -> bool:
        return False


def _service(*models: ForecastModel) -> ForecastService:
    settings = Settings(data_source="synthetic", backtest_cuts=7, backtest_step=5)
    provider = SyntheticProvider(end_date="2026-11-25")
    return ForecastService(provider=provider, models={m.name: m for m in models}, settings=settings)


def test_models_are_warmed_up_before_any_prediction():
    model = RecordingModel()
    _service(model).backtest("NVDA", 5, [])
    assert model.events[0] == "warmup"
    assert model.events.count("warmup") == 1
    assert model.events.count("predict") == 7


def test_forecast_also_warms_up_model():
    model = RecordingModel()
    _service(model).forecast("NVDA", 5, ["Recording"])
    assert model.events == ["warmup", "predict"]


def test_unknown_model_name_is_rejected_before_loading_data():
    with pytest.raises(UnknownModelError, match="Magic"):
        _service(RecordingModel()).forecast("NVDA", 5, ["Magic"])


def test_explicitly_requested_unavailable_model_is_rejected():
    with pytest.raises(ModelUnavailableError):
        _service(UnavailableModel()).forecast("NVDA", 5, ["Unavailable"])


def test_empty_model_list_skips_unavailable_models():
    run = _service(RecordingModel(), UnavailableModel()).forecast("NVDA", 5, [])
    assert list(run.forecasts) == ["Recording"]

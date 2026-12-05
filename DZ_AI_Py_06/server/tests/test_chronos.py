import numpy as np
import pytest

from stock_server.errors import ModelUnavailableError
from stock_server.forecasting.chronos import ChronosBoltModel

CHRONOS_READY = ChronosBoltModel().is_available()


def test_construction_does_not_load_weights():
    assert ChronosBoltModel()._pipeline is None


@pytest.mark.skipif(CHRONOS_READY, reason="Chronos установлен: проверяем реальный путь ниже")
def test_predict_without_dependencies_raises_clear_error():
    with pytest.raises(ModelUnavailableError, match="chronos-forecasting"):
        ChronosBoltModel().predict(np.arange(100, dtype=float), horizon=5)


@pytest.mark.skipif(not CHRONOS_READY, reason="Нужны пакеты chronos-forecasting и torch")
def test_real_model_returns_ordered_quantiles():
    forecast = ChronosBoltModel().predict(np.linspace(100, 120, 200), horizon=5)
    assert forecast.q10 is not None and forecast.q90 is not None
    assert np.all(forecast.q10 <= forecast.median + 1e-6)
    assert np.all(forecast.median <= forecast.q90 + 1e-6)

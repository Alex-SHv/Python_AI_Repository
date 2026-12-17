import numpy as np

from .base import Forecast, ForecastModel


class NaiveModel(ForecastModel):
    name = "Naive"
    description = "Наивный прогноз: последняя известная цена повторяется на весь горизонт"
    has_quantiles = False

    def predict(self, values: np.ndarray, horizon: int) -> Forecast:
        last = float(np.asarray(values, dtype=float)[-1])
        return Forecast(median=np.full(horizon, last, dtype=float))

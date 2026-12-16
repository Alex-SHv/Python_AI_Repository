from __future__ import annotations

import importlib.util
import threading

import numpy as np

from ..errors import ModelUnavailableError
from .base import Forecast, ForecastModel

_REQUIRED_PACKAGES = ("chronos", "torch")


class ChronosBoltModel(ForecastModel):
    name = "Chronos-Bolt"
    description = "Предобученная модель Amazon Chronos-Bolt с квантилями 10 / 50 / 90 %"
    has_quantiles = True

    def __init__(self, model_id: str = "amazon/chronos-bolt-small", device: str = "cpu") -> None:
        self._model_id = model_id
        self._device = device
        self._pipeline = None
        self._lock = threading.Lock()

    def is_available(self) -> bool:
        return all(importlib.util.find_spec(pkg) is not None for pkg in _REQUIRED_PACKAGES)

    def _require_available(self) -> None:
        if not self.is_available():
            raise ModelUnavailableError(
                "Модель Chronos-Bolt недоступна: установите пакеты chronos-forecasting и torch "
                "(см. server/requirements-chronos.txt)"
            )

    def _get_pipeline(self):
        if self._pipeline is None:
            with self._lock:
                if self._pipeline is None:
                    self._require_available()
                    from chronos import BaseChronosPipeline

                    self._pipeline = BaseChronosPipeline.from_pretrained(
                        self._model_id, device_map=self._device
                    )
        return self._pipeline

    def warmup(self) -> None:
        self._get_pipeline()

    def predict(self, values: np.ndarray, horizon: int) -> Forecast:
        self._require_available()
        import torch

        pipeline = self._get_pipeline()
        context = torch.tensor(np.asarray(values, dtype=np.float32))
        quantiles, _ = pipeline.predict_quantiles(
            context,
            prediction_length=horizon,
            quantile_levels=[0.1, 0.5, 0.9],
        )
        q = quantiles[0].detach().cpu().numpy()
        return Forecast(
            median=q[:, 1].astype(float),
            q10=q[:, 0].astype(float),
            q90=q[:, 2].astype(float),
        )

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Forecast:

    median: np.ndarray
    q10: np.ndarray | None = None
    q90: np.ndarray | None = None


class ForecastModel(ABC):
    name: str = ""
    description: str = ""
    has_quantiles: bool = False

    def is_available(self) -> bool:
        return True

    def warmup(self) -> None:
        """Подготовить модель заранее (например, загрузить веса).

        Сервис вызывает этот метод до замеров времени, поэтому загрузка не попадает в статистику скорости.
        """

    @abstractmethod
    def predict(self, values: np.ndarray, horizon: int) -> Forecast:
        """values — история цен по возрастанию дат; horizon — число торговых дней вперёд."""

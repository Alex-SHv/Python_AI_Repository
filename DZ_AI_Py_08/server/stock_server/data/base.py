from abc import ABC, abstractmethod

import pandas as pd


class PriceProvider(ABC):
    """Источник дневных цен закрытия.

    Возвращает pd.Series: индекс — DatetimeIndex по возрастанию дат, значения — цены Close без пропусков.
    """

    @abstractmethod
    def load_close(self, ticker: str, years: int) -> pd.Series:
        """Загрузить историю цен закрытия за последние `years` лет."""

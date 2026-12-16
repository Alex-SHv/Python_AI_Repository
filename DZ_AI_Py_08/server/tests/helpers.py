from stock_server.data.synthetic_provider import SyntheticProvider
from stock_server.errors import TickerNotFoundError

LAST_DAY = "2026-11-25"


class RejectingProvider(SyntheticProvider):

    def load_close(self, ticker, years):
        if ticker == "NOPE":
            raise TickerNotFoundError(f"Нет данных для тикера {ticker}")
        return super().load_close(ticker, years)


class ShortHistoryProvider(SyntheticProvider):

    def load_close(self, ticker, years):
        return super().load_close(ticker, years).iloc[-40:]

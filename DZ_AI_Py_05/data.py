import pandas as pd
import pandas_market_calendars as mcal
import yfinance as yf

def load_data(ticker: str, years: int = 3) -> pd.DataFrame:
    df = yf.download(ticker, period=f"{years}y", progress=False)
    if df.empty:
        raise ValueError(f"Нет данных для {ticker}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df[["Open", "High", "Low", "Close", "Volume"]]
    print("Пропуски:\n", df.isna().sum())
    return df.sort_index().dropna()

def next_trading_days(last_date: pd.Timestamp, n: int) -> pd.DatetimeIndex:
    nyse = mcal.get_calendar("NYSE")
    sched = nyse.schedule(start_date=last_date + pd.Timedelta(days=1),
                          end_date=last_date + pd.Timedelta(days=n * 3))
    return sched.index[:n]
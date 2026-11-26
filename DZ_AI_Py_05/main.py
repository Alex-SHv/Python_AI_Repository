import os
import pandas as pd

from data import load_data, next_trading_days
from models import MODELS
from evaluate import run_backtest
from grafic import plot_forecast

TICKERS = ["AAPL", "MSFT", "NVDA"]


def choose_models():
    names = list(MODELS)
    print("Доступные модели:")
    for i, name in enumerate(names, 1):
        print(f"  {i} — {name}")
    raw = input("Номера через запятую (например, 1 или 1,2; Enter — все): ").replace(" ", "")
    if not raw:
        return dict(MODELS)
    picked = []
    for part in raw.split(","):
        if not part.isdigit() or not 1 <= int(part) <= len(names):
            raise SystemExit(f"Нет модели с номером «{part}»")
        picked.append(names[int(part) - 1])
    return {name: MODELS[name] for name in dict.fromkeys(picked)}


def run_one(ticker, horizon, chosen, stock_rows, cmp_rows):
    df = load_data(ticker)
    close = df["Close"]
    last_date, last_price = close.index[-1], float(close.iloc[-1])
    forecast_dates = next_trading_days(last_date, horizon)

    for name, fn in chosen.items():
        fc = fn(close.to_numpy(), horizon)
        table = pd.DataFrame({"Дата": forecast_dates, "Прогноз": fc["median"]})
        table["Изменение"] = table["Прогноз"] - last_price
        table["Изменение, %"] = table["Изменение"] / last_price * 100
        table = table.round({"Прогноз": 2, "Изменение": 2, "Изменение, %": 2})
        print(f"\n{ticker} · {name}\n{table.to_string(index=False)}")

        for d, p in zip(forecast_dates, fc["median"]):
            stock_rows.append({
                "company": ticker, "model": name,
                "forecast_made_on": last_date.date(),
                "last_actual_price": round(last_price, 2),
                "forecast_date": d.date(),
                "predicted_price": round(float(p), 2),
                "actual_price": None, "abs_error": None,
            })

        metrics, det = run_backtest(close, fn, horizon)
        cmp_rows.append({
            "Модель": name, "Компания": ticker, "Горизонт": horizon,
            "MAE": round(metrics["MAE"], 3), "RMSE": round(metrics["RMSE"], 3),
            "MAPE, %": round(metrics["MAPE"], 2),
            "Время на прогноз, с": round(metrics["sec_per_forecast"], 3),
        })
        for r in det.itertuples():
            stock_rows.append({
                "company": ticker, "model": name,
                "forecast_made_on": r.made_on.date(),
                "last_actual_price": round(float(close.loc[r.made_on]), 2),
                "forecast_date": r.forecast_date.date(),
                "predicted_price": round(float(r.predicted), 2),
                "actual_price": round(float(r.actual), 2),
                "abs_error": round(float(r.abs_error), 2),
            })

        plot_forecast(ticker, close, forecast_dates, fc, name, horizon,
                      f"charts/{ticker}_{name}_{horizon}d.png")


def main():
    os.makedirs("charts", exist_ok=True)
    os.makedirs("results", exist_ok=True)

    ticker = input(f"Компания {TICKERS} (Enter — все): ").strip().upper()
    horizon = int(input("Горизонт: 5, 10 или 30 торговых дней: "))
    if horizon not in (5, 10, 30):
        raise SystemExit("Допустимо только 5, 10 или 30")
    chosen = choose_models()

    stock_rows, cmp_rows = [], []
    for t in ([ticker] if ticker else TICKERS):
        run_one(t, horizon, chosen, stock_rows, cmp_rows)

    pd.DataFrame(stock_rows).to_csv("results/stock_predictions.csv",
                                    index=False, encoding="utf-8-sig")
    pd.DataFrame(cmp_rows).to_csv("results/model_comparison.csv",
                                  index=False, encoding="utf-8-sig")
    print("Готово: см. папки charts/ и results/")


if __name__ == "__main__":
    main()
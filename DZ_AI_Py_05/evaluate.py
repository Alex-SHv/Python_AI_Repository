import time
import numpy as np
import pandas as pd

def errors(actual, pred):
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    diff = pred - actual
    mae = np.mean(np.abs(diff))
    rmse = np.sqrt(np.mean(diff ** 2))
    mape = np.mean(np.abs(diff / actual)) * 100
    return mae, rmse, mape

def run_backtest(close, forecast_fn, horizon, n_cuts=7, step=5):
    values, dates = close.to_numpy(), close.index
    cuts = [len(values) - horizon - i * step for i in range(n_cuts)]
    parts = []
    t0 = time.perf_counter()
    for c in cuts:
        pred = forecast_fn(values[:c], horizon)["median"]
        parts.append(pd.DataFrame({
            "made_on": dates[c - 1],
            "forecast_date": dates[c:c + horizon],
            "predicted": pred,
            "actual": values[c:c + horizon],
        }))
    elapsed = time.perf_counter() - t0
    details = pd.concat(parts, ignore_index=True)
    details["abs_error"] = (details["predicted"] - details["actual"]).abs()
    mae, rmse, mape = errors(details["actual"], details["predicted"])
    metrics = {"MAE": mae, "RMSE": rmse, "MAPE": mape,
               "sec_per_forecast": elapsed / n_cuts}
    return metrics, details
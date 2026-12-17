import type { BacktestReport, ForecastResult } from "../../api";
import type { TickerResult } from "../../hooks/useAnalysis";

export const readyForecasts = (results: readonly TickerResult[]): ForecastResult[] =>
  results.flatMap((r) => (r.forecast.status === "ready" ? [r.forecast.data] : []));

export const readyBacktests = (results: readonly TickerResult[]): BacktestReport[] =>
  results.flatMap((r) => (r.backtest.status === "ready" ? [r.backtest.data] : []));

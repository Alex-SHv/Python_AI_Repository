import { useCallback, useEffect, useRef, useState } from "react";

import { api, isAbort, type BacktestReport, type ForecastResult, type Horizon } from "../api";
import { errorText, failed, loading, ready, type Remote } from "../lib/remote";

export interface AnalysisParams {
  tickers: string[];
  horizon: Horizon;
  /** Названия моделей; пустой список — все доступные на сервере. */
  models: string[];
}

/** Результат по одной компании. Прогноз и бэктест грузятся независимо: сбой одного не мешает другому. */
export interface TickerResult {
  ticker: string;
  forecast: Remote<ForecastResult>;
  backtest: Remote<BacktestReport>;
}

export interface AnalysisState {
  params: AnalysisParams | null;
  results: TickerResult[];
  running: boolean;
}

const IDLE: AnalysisState = { params: null, results: [], running: false };

/**
 * Запускает расчёт по всем выбранным компаниям параллельно.
 * Результаты появляются по мере готовности; новый запуск или cancel() отменяет предыдущий.
 */
export function useAnalysis() {
  const [state, setState] = useState<AnalysisState>(IDLE);
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => () => controllerRef.current?.abort(), []);

  const run = useCallback((params: AnalysisParams) => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    const opts = { signal: controller.signal };

    setState({
      params,
      running: true,
      results: params.tickers.map((ticker) => ({ ticker, forecast: loading(), backtest: loading() })),
    });

    const patch = (ticker: string, change: Partial<Omit<TickerResult, "ticker">>) => {
      if (controller.signal.aborted) return;
      setState((prev) => ({
        ...prev,
        results: prev.results.map((r) => (r.ticker === ticker ? { ...r, ...change } : r)),
      }));
    };

    const tasks = params.tickers.flatMap((ticker) => [
      api
        .forecast(ticker, params.horizon, params.models, opts)
        .then((data) => patch(ticker, { forecast: ready(data) }))
        .catch((e) => !isAbort(e) && patch(ticker, { forecast: failed(errorText(e)) })),
      api
        .backtest(ticker, params.horizon, params.models, opts)
        .then((data) => patch(ticker, { backtest: ready(data) }))
        .catch((e) => !isAbort(e) && patch(ticker, { backtest: failed(errorText(e)) })),
    ]);

    void Promise.all(tasks).then(() => {
      if (!controller.signal.aborted) setState((prev) => ({ ...prev, running: false }));
    });
  }, []);

  const cancel = useCallback(() => {
    controllerRef.current?.abort();
    setState((prev) => ({
      ...prev,
      running: false,
      results: prev.results.map((r) => ({
        ...r,
        forecast: r.forecast.status === "loading" ? failed("Отменено") : r.forecast,
        backtest: r.backtest.status === "loading" ? failed("Отменено") : r.backtest,
      })),
    }));
  }, []);

  return { state, run, cancel };
}

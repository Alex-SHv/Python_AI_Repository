/**
 * Контракт API v1. Зеркало server/stock_server/api/schemas.py.
 * Даты приходят строками ISO («2026-11-25»), массивы параллельны друг другу.
 */

export const HORIZONS = [5, 10, 30] as const;
export type Horizon = (typeof HORIZONS)[number];

export interface HealthInfo {
  status: string;
  data_source: string;
  version: string;
}

export interface ModelInfo {
  name: string;
  description: string;
  has_quantiles: boolean;
  available: boolean;
}

export interface ModelForecast {
  model: string;
  median: number[];
  q10: number[] | null;
  q90: number[] | null;
}

export interface ForecastResult {
  ticker: string;
  horizon: number;
  last_date: string;
  last_price: number;
  history_dates: string[];
  history_close: number[];
  forecast_dates: string[];
  forecasts: ModelForecast[];
}

export interface BacktestMetrics {
  mae: number;
  rmse: number;
  mape: number;
  sec_per_forecast: number;
}

export interface BacktestPoint {
  made_on: string;
  made_on_price: number;
  forecast_date: string;
  predicted: number;
  actual: number;
  abs_error: number;
}

export interface ModelBacktest {
  model: string;
  metrics: BacktestMetrics;
  points: BacktestPoint[];
}

export type ExperimentStatus =
  | "draft"
  | "active"
  | "paused"
  | "finished";

export interface ExperimentVariant {
  weight: number;
}

export interface ExperimentConfig {
  variants: Record<string, ExperimentVariant>;
}

export interface Experiment {
  id: number;
  name: string;
  description: string | null;
  status: ExperimentStatus;
  config: ExperimentConfig;
  created_at: string;
  updated_at: string;
}

export interface ExperimentCreate {
  name: string;
  description: string;
  status: ExperimentStatus;
  config: ExperimentConfig;
}

export interface ExperimentAnalytics {
  experiment_id: number;
  total_backtests: number;
  variants: Record<
    string,
    {
      backtests: number;
      average_mae: number;
      average_rmse: number;
      average_mape: number;
      average_seconds: number;
    }
  >;
}

export interface BacktestReport {
  ticker: string;
  horizon: number;
  results: ModelBacktest[];
}

/** Суточная квота внутренних токенов (GET /tokens/usage). Зеркало TokenUsageResponse на сервере. */
export interface TokenUsage {
  enabled: boolean;
  subject: string;
  daily_limit: number;
  used: number;
  remaining: number;
  /** Начало новых суток квоты, UTC. */
  resets_at: string;
  max_per_request: number;
  /** Цена прогноза одной моделью. */
  prices: Record<string, number>;
  /** Бэктест стоит цену прогноза, умноженную на это число. */
  backtest_multiplier: number;
}

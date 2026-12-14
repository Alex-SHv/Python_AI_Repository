/**
 * Сохранение результатов в CSV. Имена файлов и колонки совпадают с консольной версией проекта
 * (stock_predictions.csv и model_comparison.csv); кодировка UTF-8 с BOM, чтобы Excel открыл кириллицу.
 */

import type { BacktestReport, ForecastResult } from "../api";

export const PREDICTION_COLUMNS = [
  "company",
  "model",
  "forecast_made_on",
  "last_actual_price",
  "forecast_date",
  "predicted_price",
  "actual_price",
  "abs_error",
] as const;

export const COMPARISON_COLUMNS = ["Модель", "Компания", "Горизонт", "MAE", "RMSE", "MAPE, %", "Время на прогноз, с"] as const;

export const PREDICTIONS_FILENAME = "stock_predictions.csv";
export const COMPARISON_FILENAME = "model_comparison.csv";

type Cell = string | number | null;
type Row = Cell[];

const round = (value: number, digits: number): number => Number(value.toFixed(digits));

export function predictionRows(forecasts: readonly ForecastResult[], backtests: readonly BacktestReport[]): Row[] {
  const rows: Row[] = [];
  // Живые прогнозы: фактической цены на будущие даты ещё нет, поэтому две последние колонки пустые.
  for (const fc of forecasts) {
    for (const mf of fc.forecasts) {
      fc.forecast_dates.forEach((date, i) => {
        rows.push([fc.ticker, mf.model, fc.last_date, round(fc.last_price, 2), date, round(mf.median[i], 2), null, null]);
      });
    }
  }
  for (const report of backtests) {
    for (const mb of report.results) {
      for (const p of mb.points) {
        rows.push([
          report.ticker,
          mb.model,
          p.made_on,
          round(p.made_on_price, 2),
          p.forecast_date,
          round(p.predicted, 2),
          round(p.actual, 2),
          round(p.abs_error, 2),
        ]);
      }
    }
  }
  return rows;
}

export function comparisonRows(backtests: readonly BacktestReport[]): Row[] {
  return backtests.flatMap((report) =>
    report.results.map((mb): Row => [
      mb.model,
      report.ticker,
      report.horizon,
      round(mb.metrics.mae, 3),
      round(mb.metrics.rmse, 3),
      round(mb.metrics.mape, 2),
      round(mb.metrics.sec_per_forecast, 3),
    ]),
  );
}

function escapeCell(cell: Cell): string {
  if (cell === null) return "";
  const text = String(cell);
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export function toCsv(header: readonly string[], rows: readonly Row[]): string {
  return [header, ...rows].map((row) => row.map(escapeCell).join(",")).join("\r\n") + "\r\n";
}

export const buildPredictionsCsv = (forecasts: readonly ForecastResult[], backtests: readonly BacktestReport[]) =>
  toCsv(PREDICTION_COLUMNS, predictionRows(forecasts, backtests));

export const buildComparisonCsv = (backtests: readonly BacktestReport[]) =>
  toCsv(COMPARISON_COLUMNS, comparisonRows(backtests));

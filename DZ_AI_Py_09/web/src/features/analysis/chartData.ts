/** Преобразование ответов сервера в ряды для графиков. Чистые функции, без React. */

import type { BacktestPoint, ForecastResult, ModelForecast } from "../../api";
import type { BandPoint, Point } from "../../lib/chartScale";
import { toTime } from "../../lib/format";
import { movingAverage, sharpMoves } from "../../lib/series";

export const MA_WINDOW = 20;
export const RECENT_DAYS = 30;

export function historyPoints(fc: ForecastResult): Point[] {
  return fc.history_dates.map((date, i) => ({ t: toTime(date), y: fc.history_close[i] }));
}

export function movingAveragePoints(history: readonly Point[]): Point[] {
  return movingAverage(
    history.map((p) => p.y),
    MA_WINDOW,
  ).flatMap((value, i) => (value === null ? [] : [{ t: history[i].t, y: value }]));
}

/** Точки с ростом / падением за 5 торговых дней на 3% и больше. */
export function sharpMovePoints(history: readonly Point[]) {
  const { up, down } = sharpMoves(history.map((p) => p.y));
  return { up: up.map((i) => history[i]), down: down.map((i) => history[i]) };
}

export function forecastPoints(fc: ForecastResult, mf: ModelForecast): Point[] {
  return fc.forecast_dates.map((date, i) => ({ t: toTime(date), y: mf.median[i] }));
}

export function bandPoints(fc: ForecastResult, mf: ModelForecast): BandPoint[] {
  const { q10, q90 } = mf;
  if (!q10 || !q90) return [];
  return fc.forecast_dates.map((date, i) => ({ t: toTime(date), lo: q10[i], hi: q90[i] }));
}

/** Бэктест: прогноз и факт на одну и ту же дату, по возрастанию дат. */
export function backtestSeries(points: readonly BacktestPoint[]) {
  const sorted = [...points].sort((a, b) => toTime(a.forecast_date) - toTime(b.forecast_date));
  return {
    actual: sorted.map((p): Point => ({ t: toTime(p.forecast_date), y: p.actual })),
    predicted: sorted.map((p): Point => ({ t: toTime(p.forecast_date), y: p.predicted })),
  };
}

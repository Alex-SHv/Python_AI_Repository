import { describe, expect, it } from "vitest";

import type { ForecastResult } from "../../api";
import { backtestSeries, bandPoints, forecastPoints, historyPoints, movingAveragePoints } from "./chartData";

const fc: ForecastResult = {
  ticker: "AAPL",
  horizon: 5,
  last_date: "2026-01-05",
  last_price: 10,
  history_dates: ["2026-01-02", "2026-01-05"],
  history_close: [9, 10],
  forecast_dates: ["2026-01-06", "2026-01-07"],
  forecasts: [
    { model: "A", median: [10, 11], q10: [9, 9.5], q90: [11, 12.5] },
    { model: "B", median: [10, 10], q10: null, q90: null },
  ],
};

describe("chartData", () => {
  it("даты переводятся в UTC-время без сдвига часового пояса", () => {
    const [first] = historyPoints(fc);
    expect(new Date(first.t).toISOString()).toBe("2026-01-02T00:00:00.000Z");
    expect(first.y).toBe(9);
  });

  it("строит прогноз и полосу квантилей; без квантилей полоса пуста", () => {
    expect(forecastPoints(fc, fc.forecasts[0]).map((p) => p.y)).toEqual([10, 11]);
    expect(bandPoints(fc, fc.forecasts[0]).map((p) => [p.lo, p.hi])).toEqual([[9, 11], [9.5, 12.5]]);
    expect(bandPoints(fc, fc.forecasts[1])).toEqual([]);
  });

  it("MA20 не содержит точек, пока не накоплено 20 значений", () => {
    expect(movingAveragePoints(historyPoints(fc))).toEqual([]);
  });

  it("бэктест сортируется по дате прогноза", () => {
    const { actual, predicted } = backtestSeries([
      { made_on: "b", made_on_price: 0, forecast_date: "2026-02-10", predicted: 2, actual: 20, abs_error: 18 },
      { made_on: "a", made_on_price: 0, forecast_date: "2026-02-03", predicted: 1, actual: 10, abs_error: 9 },
    ]);
    expect(actual.map((p) => p.y)).toEqual([10, 20]);
    expect(predicted.map((p) => p.y)).toEqual([1, 2]);
  });
});

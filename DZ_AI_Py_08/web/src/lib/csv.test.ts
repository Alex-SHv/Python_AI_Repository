import { describe, expect, it } from "vitest";

import type { BacktestReport, ForecastResult } from "../api";
import { COMPARISON_COLUMNS, PREDICTION_COLUMNS, buildComparisonCsv, buildPredictionsCsv, toCsv } from "./csv";

const forecast: ForecastResult = {
  ticker: "NVDA",
  horizon: 5,
  last_date: "2026-11-25",
  last_price: 100.126,
  history_dates: ["2026-11-24", "2026-11-25"],
  history_close: [99, 100.126],
  forecast_dates: ["2026-11-27", "2026-11-30"],
  forecasts: [{ model: "Naive", median: [100.126, 100.126], q10: null, q90: null }],
};

const backtest: BacktestReport = {
  ticker: "NVDA",
  horizon: 5,
  results: [
    {
      model: "Naive",
      metrics: { mae: 1.23456, rmse: 2.34567, mape: 1.2345, sec_per_forecast: 0.00123 },
      points: [
        { made_on: "2026-10-01", made_on_price: 90.006, forecast_date: "2026-10-08", predicted: 90, actual: 92.5, abs_error: 2.5 },
      ],
    },
  ],
};

describe("toCsv", () => {
  it("экранирует запятые и кавычки, null — пустая ячейка", () => {
    expect(toCsv(["a,b", "c"], [['x"y', null]])).toBe('"a,b",c\r\n"x""y",\r\n');
  });
});

describe("buildPredictionsCsv", () => {
  const lines = buildPredictionsCsv([forecast], [backtest]).trimEnd().split("\r\n");

  it("использует колонки консольной версии", () => {
    expect(lines[0]).toBe(PREDICTION_COLUMNS.join(","));
  });
  it("живой прогноз: фактическая цена пуста, значения округлены до центов", () => {
    expect(lines[1]).toBe("NVDA,Naive,2026-11-25,100.13,2026-11-27,100.13,,");
    expect(lines).toHaveLength(1 + 2 + 1);
  });
  it("бэктест: факт и ошибка заполнены", () => {
    expect(lines[3]).toBe("NVDA,Naive,2026-10-01,90.01,2026-10-08,90,92.5,2.5");
  });
});

describe("buildComparisonCsv", () => {
  it("колонка «MAPE, %» заключается в кавычки, метрики округлены как раньше", () => {
    const [header, row] = buildComparisonCsv([backtest]).trimEnd().split("\r\n");
    expect(header).toBe(COMPARISON_COLUMNS.map((c) => (c.includes(",") ? `"${c}"` : c)).join(","));
    expect(row).toBe("Naive,NVDA,5,1.235,2.346,1.23,0.001");
  });
});

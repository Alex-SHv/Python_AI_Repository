import { useState } from "react";

import { ErrorBanner } from "../../components/ErrorBanner";
import { SegmentedControl } from "../../components/SegmentedControl";
import { Spinner } from "../../components/Spinner";
import type { TickerResult } from "../../hooks/useAnalysis";
import { BacktestChart, BacktestPoints } from "./BacktestSection";
import { ForecastCharts } from "./ForecastCharts";
import { ForecastSummary } from "./ForecastSummary";
import { ForecastTable } from "./ForecastTable";
import { MetricsTable } from "./MetricsTable";

/** Всё по одной компании: прогноз, графики, таблица и бэктест. */
export function TickerPanel({ result }: { result: TickerResult }) {
  const { ticker, forecast, backtest } = result;
  const [chosen, setChosen] = useState<string | null>(null);

  const modelNames =
    forecast.status === "ready"
      ? forecast.data.forecasts.map((f) => f.model)
      : backtest.status === "ready"
        ? backtest.data.results.map((r) => r.model)
        : [];
  const active = chosen && modelNames.includes(chosen) ? chosen : (modelNames[0] ?? null);
  const picker =
    modelNames.length > 1 && active ? (
      <SegmentedControl
        label={`Модель, ${ticker}`}
        options={modelNames.map((name) => ({ value: name, label: name }))}
        value={active}
        onChange={setChosen}
      />
    ) : null;

  const forecastModel = forecast.status === "ready" ? forecast.data.forecasts.find((f) => f.model === active) : undefined;
  const backtestModel = backtest.status === "ready" ? backtest.data.results.find((r) => r.model === active) : undefined;

  return (
    <div className="chart-stack" role="tabpanel" aria-label={ticker}>
      <section className="card">
        <div className="panel-title">
          <h3>Прогноз {ticker}</h3>
          {picker}
        </div>
        {forecast.status === "loading" && <Pending text="Считаем прогноз…" />}
        {forecast.status === "error" && <ErrorBanner title={`Не удалось получить прогноз ${ticker}`}>{forecast.message}</ErrorBanner>}
        {forecast.status === "ready" && (
          <div className="chart-stack">
            <ForecastSummary forecast={forecast.data} />
            {forecastModel && <ForecastCharts forecast={forecast.data} model={forecastModel} />}
            {forecastModel && <ForecastTable forecast={forecast.data} model={forecastModel} />}
          </div>
        )}
      </section>

      <section className="card">
        <div className="panel-title">
          <h3>Бэктест {ticker}</h3>
        </div>
        {backtest.status === "loading" && <Pending text="Проверяем модели на прошлых данных…" />}
        {backtest.status === "error" && <ErrorBanner title={`Не удалось выполнить бэктест ${ticker}`}>{backtest.message}</ErrorBanner>}
        {backtest.status === "ready" && (
          <div className="chart-stack">
            <MetricsTable results={backtest.data.results} ticker={ticker} />
            {backtestModel && <BacktestChart result={backtestModel} />}
            {backtestModel && (
              <details>
                <summary>Все точки бэктеста ({backtestModel.points.length})</summary>
                <BacktestPoints result={backtestModel} />
              </details>
            )}
            <p className="note">
              Модель на каждой дате видит только прошлое. MAE и RMSE — в долларах, MAPE — в процентах от фактической цены.
            </p>
          </div>
        )}
      </section>
    </div>
  );
}

function Pending({ text }: { text: string }) {
  return (
    <div className="placeholder">
      <Spinner /> {text}
    </div>
  );
}

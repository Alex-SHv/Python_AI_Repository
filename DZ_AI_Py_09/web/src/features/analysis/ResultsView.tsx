import { useState } from "react";

import { Spinner } from "../../components/Spinner";
import type { AnalysisState } from "../../hooks/useAnalysis";
import { ComparisonTable } from "./ComparisonTable";
import { ExportButtons } from "./ExportButtons";
import { TickerPanel } from "./TickerPanel";
import { readyBacktests } from "./selectors";

export function ResultsView({ state }: { state: AnalysisState }) {
  const { params, results, running } = state;
  const [chosen, setChosen] = useState<string | null>(null);

  if (!params) {
    return <div className="card empty">Выберите параметры и нажмите «Рассчитать».</div>;
  }

  const active = results.find((r) => r.ticker === chosen) ?? results[0];
  const reports = readyBacktests(results);

  return (
    <section aria-label="Результаты" className="chart-stack">
      <div className="results-head">
        <h2>Результаты · горизонт {params.horizon} торговых дней</h2>
        <ExportButtons results={results} />
      </div>

      <div className="tabs" role="tablist" aria-label="Компании">
        {results.map((r) => {
          const failed = r.forecast.status === "error" && r.backtest.status === "error";
          const pending = r.forecast.status === "loading" || r.backtest.status === "loading";
          return (
            <button
              key={r.ticker}
              type="button"
              role="tab"
              className="tab"
              aria-selected={r.ticker === active.ticker}
              onClick={() => setChosen(r.ticker)}
            >
              {r.ticker}
              {pending && running && <Spinner label={`${r.ticker}: идёт расчёт`} />}
              {failed && <span className="badge-err" title="Ошибка">⚠</span>}
            </button>
          );
        })}
      </div>

      <TickerPanel key={active.ticker} result={active} />

      {results.length > 1 && reports.length > 0 && (
        <section className="card">
          <h2 className="card__title">Сравнение моделей по всем компаниям</h2>
          <ComparisonTable reports={reports} />
        </section>
      )}
    </section>
  );
}

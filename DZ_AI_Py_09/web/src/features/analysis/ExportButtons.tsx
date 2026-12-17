import type { TickerResult } from "../../hooks/useAnalysis";
import {
  COMPARISON_FILENAME,
  PREDICTIONS_FILENAME,
  buildComparisonCsv,
  buildPredictionsCsv,
} from "../../lib/csv";
import { downloadText } from "../../lib/download";
import { readyBacktests, readyForecasts } from "./selectors";

/** Два CSV, как в консольной версии: stock_predictions.csv и model_comparison.csv. */
export function ExportButtons({ results }: { results: TickerResult[] }) {
  const forecasts = readyForecasts(results);
  const backtests = readyBacktests(results);
  const empty = forecasts.length === 0 && backtests.length === 0;

  return (
    <div className="toolbar">
      <button
        type="button"
        className="btn btn--ghost btn--small"
        disabled={empty}
        onClick={() => downloadText(PREDICTIONS_FILENAME, buildPredictionsCsv(forecasts, backtests))}
      >
        ⬇ Прогнозы (CSV)
      </button>
      <button
        type="button"
        className="btn btn--ghost btn--small"
        disabled={backtests.length === 0}
        onClick={() => downloadText(COMPARISON_FILENAME, buildComparisonCsv(backtests))}
      >
        ⬇ Сравнение моделей (CSV)
      </button>
    </div>
  );
}

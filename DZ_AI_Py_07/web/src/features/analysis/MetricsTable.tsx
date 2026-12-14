import type { ModelBacktest } from "../../api";
import { formatPrice } from "../../lib/format";

const num = (value: number, digits: number) =>
  new Intl.NumberFormat("ru-RU", { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);

/** Метрики бэктеста по моделям; лучшая по MAPE отмечена, если моделей несколько. */
export function MetricsTable({ results, ticker }: { results: ModelBacktest[]; ticker?: string }) {
  const best = results.length > 1 ? Math.min(...results.map((r) => r.metrics.mape)) : null;
  return (
    <div className="table-wrap">
      <table className="data-table">
        <caption className="visually-hidden">Метрики бэктеста{ticker ? `, ${ticker}` : ""}</caption>
        <thead>
          <tr>
            <th scope="col">Модель</th>
            <th scope="col">MAE, $</th>
            <th scope="col">RMSE, $</th>
            <th scope="col">MAPE, %</th>
            <th scope="col">Время на прогноз, с</th>
          </tr>
        </thead>
        <tbody>
          {results.map(({ model, metrics }) => (
            <tr key={model} className={best === metrics.mape ? "is-best" : undefined}>
              <td>
                {model} {best === metrics.mape && <span className="best-mark" title="Наименьшая ошибка MAPE">✓</span>}
              </td>
              <td>{formatPrice(metrics.mae)}</td>
              <td>{formatPrice(metrics.rmse)}</td>
              <td>{num(metrics.mape, 2)}</td>
              <td>{num(metrics.sec_per_forecast, 3)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

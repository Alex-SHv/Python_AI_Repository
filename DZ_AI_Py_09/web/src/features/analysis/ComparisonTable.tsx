import type { BacktestReport } from "../../api";
import { formatPrice } from "../../lib/format";

const num = (value: number, digits: number) =>
  new Intl.NumberFormat("ru-RU", { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);

/** Сводка бэктеста по всем компаниям и моделям (содержимое model_comparison.csv). */
export function ComparisonTable({ reports }: { reports: BacktestReport[] }) {
  return (
    <div className="table-wrap">
      <table className="data-table">
        <caption className="visually-hidden">Сравнение моделей по всем компаниям</caption>
        <thead>
          <tr>
            <th scope="col">Модель</th>
            <th scope="col">Компания</th>
            <th scope="col">Горизонт</th>
            <th scope="col">MAE, $</th>
            <th scope="col">RMSE, $</th>
            <th scope="col">MAPE, %</th>
            <th scope="col">Время на прогноз, с</th>
          </tr>
        </thead>
        <tbody>
          {reports.flatMap((report) =>
            report.results.map(({ model, metrics }) => (
              <tr key={`${report.ticker}-${model}`}>
                <td>{model}</td>
                <td>{report.ticker}</td>
                <td>{report.horizon}</td>
                <td>{formatPrice(metrics.mae)}</td>
                <td>{formatPrice(metrics.rmse)}</td>
                <td>{num(metrics.mape, 2)}</td>
                <td>{num(metrics.sec_per_forecast, 3)}</td>
              </tr>
            )),
          )}
        </tbody>
      </table>
    </div>
  );
}

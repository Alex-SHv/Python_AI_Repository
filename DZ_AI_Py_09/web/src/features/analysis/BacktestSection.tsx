import { useMemo } from "react";

import type { ModelBacktest } from "../../api";
import { TimeChart } from "../../components/charts/TimeChart";
import { formatDate, formatPrice, toTime } from "../../lib/format";
import { backtestSeries } from "./chartData";

/** Бэктест выбранной модели: прогноз против факта на тех же датах и таблица точек. */
export function BacktestChart({ result }: { result: ModelBacktest }) {
  const series = useMemo(() => backtestSeries(result.points), [result.points]);
  return (
    <TimeChart
      title={`Прогноз против факта (${result.model})`}
      lines={[
        { id: "actual", label: "Факт", color: "var(--series-actual)", points: series.actual, dots: true },
        { id: "predicted", label: "Прогноз", color: "var(--series-forecast)", points: series.predicted, dots: true, dashed: true },
      ]}
      height={240}
    />
  );
}

export function BacktestPoints({ result }: { result: ModelBacktest }) {
  return (
    <div className="table-wrap">
      <table className="data-table">
        <caption className="visually-hidden">Точки бэктеста, модель {result.model}</caption>
        <thead>
          <tr>
            <th scope="col">Прогноз сделан</th>
            <th scope="col">Цена в тот день, $</th>
            <th scope="col">Дата прогноза</th>
            <th scope="col">Прогноз, $</th>
            <th scope="col">Факт, $</th>
            <th scope="col">Ошибка, $</th>
          </tr>
        </thead>
        <tbody>
          {result.points.map((p) => (
            <tr key={p.made_on}>
              <td>{formatDate(toTime(p.made_on))}</td>
              <td>{formatPrice(p.made_on_price)}</td>
              <td>{formatDate(toTime(p.forecast_date))}</td>
              <td>{formatPrice(p.predicted)}</td>
              <td>{formatPrice(p.actual)}</td>
              <td>{formatPrice(p.abs_error)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

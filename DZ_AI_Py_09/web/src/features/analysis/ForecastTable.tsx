import type { ForecastResult, ModelForecast } from "../../api";
import { changePct, formatDate, formatPercent, formatPrice, formatSigned, toTime } from "../../lib/format";

export function ForecastTable({ forecast, model }: { forecast: ForecastResult; model: ModelForecast }) {
  const hasBand = model.q10 !== null && model.q90 !== null;
  return (
    <div className="table-wrap">
      <table className="data-table">
        <caption className="visually-hidden">
          Прогноз {forecast.ticker}, модель {model.model}
        </caption>
        <thead>
          <tr>
            <th scope="col">Дата</th>
            <th scope="col">Прогноз, $</th>
            <th scope="col">Изменение, $</th>
            <th scope="col">Изменение, %</th>
            {hasBand && <th scope="col">Интервал 10–90%</th>}
          </tr>
        </thead>
        <tbody>
          {forecast.forecast_dates.map((date, i) => {
            const value = model.median[i];
            const diff = value - forecast.last_price;
            return (
              <tr key={date}>
                <td>{formatDate(toTime(date))}</td>
                <td>{formatPrice(value)}</td>
                <td className={diff >= 0 ? "up" : "down"}>{formatSigned(diff)}</td>
                <td className={diff >= 0 ? "up" : "down"}>{formatPercent(changePct(forecast.last_price, value))}</td>
                {hasBand && (
                  <td>
                    {formatPrice(model.q10![i])} – {formatPrice(model.q90![i])}
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

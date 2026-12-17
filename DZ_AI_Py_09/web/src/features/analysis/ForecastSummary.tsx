import type { ForecastResult } from "../../api";
import { changePct, formatDate, formatPercent, formatPrice, toTime } from "../../lib/format";

/** Карточки по моделям: прогнозная цена на конец горизонта и её отличие от последней цены. */
export function ForecastSummary({ forecast }: { forecast: ForecastResult }) {
  const lastDate = forecast.forecast_dates[forecast.forecast_dates.length - 1];
  return (
    <div className="summary-grid">
      {forecast.forecasts.map((mf) => {
        const end = mf.median[mf.median.length - 1];
        const pct = changePct(forecast.last_price, end);
        const hasBand = mf.q10 && mf.q90;
        return (
          <div className="summary" key={mf.model}>
            <div className="summary__model">{mf.model}</div>
            <div className="summary__price">${formatPrice(end)}</div>
            <div className={`summary__sub ${pct >= 0 ? "up" : "down"}`}>
              {formatPercent(pct)} к ${formatPrice(forecast.last_price)}
            </div>
            <div className="summary__sub">на {formatDate(toTime(lastDate))}</div>
            {hasBand && (
              <div className="summary__sub">
                интервал 10–90%: {formatPrice(mf.q10![mf.q10!.length - 1])} – {formatPrice(mf.q90![mf.q90!.length - 1])}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

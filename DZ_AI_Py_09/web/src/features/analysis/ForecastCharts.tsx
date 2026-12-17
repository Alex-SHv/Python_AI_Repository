import { useMemo } from "react";

import type { ForecastResult, ModelForecast } from "../../api";
import { TimeChart } from "../../components/charts/TimeChart";
import { changePct, formatPercent, formatPrice, toTime } from "../../lib/format";
import {
  RECENT_DAYS,
  bandPoints,
  forecastPoints,
  historyPoints,
  movingAveragePoints,
  sharpMovePoints,
} from "./chartData";

interface Props {
  forecast: ForecastResult;
  model: ModelForecast;
}

/** Три панели, как в консольной версии: история, прогноз крупным планом, общий вид. */
export function ForecastCharts({ forecast, model }: Props) {
  const data = useMemo(() => {
    const history = historyPoints(forecast);
    const prediction = forecastPoints(forecast, model);
    const band = bandPoints(forecast, model);
    return {
      history,
      recent: history.slice(-RECENT_DAYS),
      ma: movingAveragePoints(history),
      moves: sharpMovePoints(history),
      prediction,
      band,
    };
  }, [forecast, model]);

  const lastTime = toTime(forecast.last_date);
  const rule = { t: lastTime, label: "Граница: история / прогноз" };
  const last = data.prediction[data.prediction.length - 1];
  const annotation = last && {
    t: last.t,
    y: last.y,
    text: `${formatPrice(last.y)} (${formatPercent(changePct(forecast.last_price, last.y))})`,
  };
  const bands = data.band.length
    ? [{ id: "band", label: "Интервал 10–90%", color: "var(--series-forecast)", points: data.band }]
    : [];
  const forecastLine = {
    id: "forecast",
    label: `Прогноз (${model.model})`,
    color: "var(--series-forecast)",
    points: data.prediction,
    width: 2,
  };

  return (
    <div className="chart-stack">
      <TimeChart
        title="1. Историческая динамика цены"
        lines={[
          { id: "close", label: "Цена закрытия", color: "var(--series-history)", points: data.history },
          { id: "ma", label: "MA 20", color: "var(--series-ma)", points: data.ma, dashed: true, width: 1.3 },
        ]}
        markers={[
          { id: "up", label: "Рост за 5 дн. ≥ +3%", color: "var(--series-up)", shape: "up", points: data.moves.up },
          { id: "down", label: "Падение за 5 дн. ≤ −3%", color: "var(--series-down)", shape: "down", points: data.moves.down },
        ]}
      />
      <TimeChart
        title={`2. Прогноз на ${forecast.horizon} торговых дней`}
        lines={[
          { id: "recent", label: `Факт (последние ${RECENT_DAYS} дн.)`, color: "var(--series-history)", points: data.recent, width: 1.8 },
          { ...forecastLine, dashed: true, dots: true },
        ]}
        bands={bands}
        rule={rule}
        annotation={annotation}
      />
      <TimeChart
        title="3. Совместный график: история и прогноз"
        lines={[
          { id: "close", label: "Фактическая цена", color: "var(--series-history)", points: data.history, width: 1.3 },
          forecastLine,
        ]}
        bands={bands}
        rule={rule}
      />
    </div>
  );
}

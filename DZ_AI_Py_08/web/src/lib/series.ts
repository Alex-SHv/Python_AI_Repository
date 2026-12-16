/** Вычисления над рядами цен для графиков (те же, что делал charts.py). */

/** Скользящая средняя; первые window-1 значений — null. */
export function movingAverage(values: readonly number[], window: number): (number | null)[] {
  const out: (number | null)[] = [];
  let sum = 0;
  for (let i = 0; i < values.length; i++) {
    sum += values[i];
    if (i >= window) sum -= values[i - window];
    out.push(i >= window - 1 ? sum / window : null);
  }
  return out;
}

/** Изменение в процентах за lag шагов; первые lag значений — null. */
export function pctChange(values: readonly number[], lag: number): (number | null)[] {
  return values.map((value, i) => (i < lag ? null : (value / values[i - lag] - 1) * 100));
}

/** Индексы, где изменение за lag шагов выросло на threshold % и больше / упало на threshold % и больше. */
export function sharpMoves(values: readonly number[], lag = 5, threshold = 3) {
  const changes = pctChange(values, lag);
  const up: number[] = [];
  const down: number[] = [];
  changes.forEach((change, i) => {
    if (change === null) return;
    if (change >= threshold) up.push(i);
    else if (change <= -threshold) down.push(i);
  });
  return { up, down };
}

/** Красивые деления оси: шаг 1/2/5 × 10^n. */
export function niceTicks(min: number, max: number, target = 5): number[] {
  if (!(max > min)) return [min];
  const rough = (max - min) / Math.max(target, 1);
  const pow = Math.pow(10, Math.floor(Math.log10(rough)));
  const unit = rough / pow;
  const step = (unit >= 5 ? 10 : unit >= 2 ? 5 : unit >= 1 ? 2 : 1) * pow;
  const ticks: number[] = [];
  for (let v = Math.ceil(min / step) * step; v <= max + step * 1e-9; v += step) {
    ticks.push(Number(v.toPrecision(12)));
  }
  return ticks;
}

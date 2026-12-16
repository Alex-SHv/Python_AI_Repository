/** Геометрия графиков: домены, шкалы, поиск ближайшей точки. Без React — легко тестируется. */

export interface Point {
  t: number;
  y: number;
}
export interface BandPoint {
  t: number;
  lo: number;
  hi: number;
}

export interface Domain {
  tMin: number;
  tMax: number;
  yMin: number;
  yMax: number;
}

export function computeDomain(
  lines: readonly (readonly Point[])[],
  bands: readonly (readonly BandPoint[])[] = [],
  markers: readonly (readonly Point[])[] = [],
): Domain | null {
  let tMin = Infinity;
  let tMax = -Infinity;
  let yMin = Infinity;
  let yMax = -Infinity;
  const see = (t: number, y: number) => {
    if (t < tMin) tMin = t;
    if (t > tMax) tMax = t;
    if (y < yMin) yMin = y;
    if (y > yMax) yMax = y;
  };
  for (const pts of [...lines, ...markers]) for (const p of pts) see(p.t, p.y);
  for (const pts of bands) {
    for (const p of pts) {
      see(p.t, p.lo);
      see(p.t, p.hi);
    }
  }
  if (!Number.isFinite(tMin)) return null;
  if (tMin === tMax) tMax = tMin + 86_400_000;
  const pad = (yMax - yMin || Math.abs(yMax) * 0.02 || 1) * 0.08;
  return { tMin, tMax, yMin: yMin - pad, yMax: yMax + pad };
}

export function linearScale(d0: number, d1: number, r0: number, r1: number): (v: number) => number {
  const k = d1 === d0 ? 0 : (r1 - r0) / (d1 - d0);
  return (v) => r0 + (v - d0) * k;
}

/** Индекс ближайшего к t значения в отсортированном по возрастанию массиве (массив не пуст). */
export function nearestIndex(sorted: readonly number[], t: number): number {
  let lo = 0;
  let hi = sorted.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (sorted[mid] < t) lo = mid + 1;
    else hi = mid;
  }
  if (lo > 0 && Math.abs(sorted[lo - 1] - t) <= Math.abs(sorted[lo] - t)) return lo - 1;
  return lo;
}

/** Равномерно расставленные по времени метки оси X. */
export function timeTicks(tMin: number, tMax: number, count: number): number[] {
  const n = Math.max(2, count);
  return Array.from({ length: n }, (_, i) => tMin + ((tMax - tMin) * i) / (n - 1));
}

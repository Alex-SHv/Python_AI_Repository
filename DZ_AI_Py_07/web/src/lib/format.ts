/** Форматирование чисел и дат для интерфейса. Даты API — «YYYY-MM-DD», всегда в UTC. */

const usd = new Intl.NumberFormat("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const formatPrice = (value: number): string => usd.format(value);

export function formatSigned(value: number, digits = 2): string {
  const text = new Intl.NumberFormat("ru-RU", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    signDisplay: "exceptZero",
  }).format(value);
  return text.replace("-", "−");
}

export const formatPercent = (value: number, digits = 2): string => `${formatSigned(value, digits)}%`;

/** «YYYY-MM-DD» → миллисекунды UTC. */
export const toTime = (iso: string): number => Date.parse(iso);

const dateFmt = new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "2-digit", year: "numeric", timeZone: "UTC" });
const shortFmt = new Intl.DateTimeFormat("ru-RU", { month: "short", year: "2-digit", timeZone: "UTC" });
const dayFmt = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", timeZone: "UTC" });

export const formatDate = (time: number): string => dateFmt.format(time);
export const formatMonth = (time: number): string => shortFmt.format(time);
export const formatDay = (time: number): string => dayFmt.format(time);

/** Относительное изменение в процентах. */
export const changePct = (from: number, to: number): number => ((to - from) / from) * 100;

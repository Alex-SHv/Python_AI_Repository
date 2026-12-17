/** Внутренние токены: уровень остатка и форматирование времени обновления квоты. */

import type { TokenUsage } from "../api";

export type TokenLevel = "ok" | "low" | "empty";

/** Доля остатка, при которой индикатор предупреждает, что токены заканчиваются. */
export const LOW_SHARE = 0.2;

export function tokenLevel(remaining: number, limit: number): TokenLevel {
  if (limit <= 0 || remaining <= 0) return "empty";
  return remaining / limit <= LOW_SHARE ? "low" : "ok";
}

/** Доля остатка от 0 до 1 для ширины шкалы. Нулевой лимит даёт пустую шкалу, а не деление на ноль. */
export function remainingShare(remaining: number, limit: number): number {
  if (limit <= 0) return 0;
  return Math.min(Math.max(remaining / limit, 0), 1);
}

/**
 * Время сервера приходит в UTC. Строку без часового пояса («2026-12-17T00:00:00») браузер
 * прочёл бы как местное время и ошибся бы на сдвиг пояса, поэтому «Z» дописывается явно.
 */
export function parseUtc(iso: string): number {
  const time = iso.indexOf("T");
  const hasZone = time !== -1 && /(?:Z|[+-]\d{2}:?\d{2})$/i.test(iso.slice(time));
  return Date.parse(hasZone ? iso : `${iso}Z`);
}

const clock = new Intl.DateTimeFormat("ru-RU", { hour: "2-digit", minute: "2-digit" });
const count = new Intl.NumberFormat("ru-RU");

export const formatCount = (value: number): string => count.format(value);

/** Когда обновится квота, в часовом поясе пользователя: «03:00». */
export const formatReset = (iso: string): string => clock.format(parseUtc(iso));

/** Подпись для подсказки: сколько что стоит. */
export function describePrices(usage: Pick<TokenUsage, "prices" | "backtest_multiplier">): string {
  const models = Object.entries(usage.prices)
    .map(([name, price]) => `${name} — ${formatCount(price)}`)
    .join(", ");
  return `Прогноз: ${models}. Бэктест стоит в ${usage.backtest_multiplier} раз больше прогноза.`;
}

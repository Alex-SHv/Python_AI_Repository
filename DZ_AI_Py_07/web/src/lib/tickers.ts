/** Проверка тикера по тем же правилам, что и на сервере (api/schemas.py). */

const TICKER_PATTERN = /^[A-Za-z0-9.\-^=]+$/;
export const MAX_TICKER_LENGTH = 15;
export const MAX_TICKERS = 10;

/** Возвращает нормализованный тикер или null, если он недопустим. */
export function normalizeTicker(raw: string): string | null {
  const value = raw.trim().toUpperCase();
  if (!value || value.length > MAX_TICKER_LENGTH || !TICKER_PATTERN.test(value)) return null;
  return value;
}

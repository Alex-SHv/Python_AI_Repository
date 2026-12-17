import type { TokenUsage } from "../api";
import type { Remote } from "../lib/remote";
import { describePrices, formatCount, formatReset, remainingShare, tokenLevel } from "../lib/tokens";

interface Props {
  usage: Remote<TokenUsage>;
}

/** Остаток суточной квоты токенов. Не показывается, пока данных нет или учёт на сервере выключен. */
export function TokenMeter({ usage }: Props) {
  if (usage.status !== "ready" || !usage.data.enabled) return null;

  const { remaining, daily_limit: limit, resets_at: resetsAt } = usage.data;
  const level = tokenLevel(remaining, limit);
  const reset = formatReset(resetsAt);

  const summary = `Осталось ${formatCount(remaining)} из ${formatCount(limit)} токенов, квота обновится в ${reset}`;
  // Цвет не единственный носитель смысла: при нехватке токенов то же сказано словами.
  const hint = level === "empty" ? `Лимит исчерпан, обновится в ${reset}` : level === "low" ? `Скоро закончатся, обновятся в ${reset}` : null;

  return (
    <div className={`tokens tokens--${level}`} title={`${summary}. ${describePrices(usage.data)}`}>
      <span className="tokens__row">
        <span className="tokens__label">Токены</span>
        <span
          className="tokens__bar"
          role="meter"
          aria-label={summary}
          aria-valuemin={0}
          aria-valuemax={Math.max(limit, 0)}
          aria-valuenow={Math.min(Math.max(remaining, 0), Math.max(limit, 0))}
        >
          <span className="tokens__fill" style={{ width: `${remainingShare(remaining, limit) * 100}%` }} />
        </span>
        <span className="tokens__value">
          <strong>{formatCount(remaining)}</strong> из {formatCount(limit)}
        </span>
      </span>
      {hint && <span className="tokens__hint">{hint}</span>}
    </div>
  );
}

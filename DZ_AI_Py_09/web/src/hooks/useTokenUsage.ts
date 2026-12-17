import { useCallback, useEffect, useState } from "react";

import { api, isAbort, type TokenUsage } from "../api";
import { errorText, failed, loading, ready, type Remote } from "../lib/remote";
import { parseUtc } from "../lib/tokens";

/** Не чаще раза в 5 секунд: защита от цикла запросов, если часы сервера и браузера расходятся. */
const MIN_RESET_DELAY_MS = 5_000;
/** Предел таймера setTimeout (~24,8 суток); дальше он срабатывает сразу. */
const MAX_TIMER_MS = 2 ** 31 - 1;

/**
 * Остаток суточной квоты токенов.
 * Данные обновляются при вызове refresh() и сами в момент, когда квота обнуляется.
 * Повторная загрузка не сбрасывает показанное значение: индикатор не мигает.
 * Пока `enabled` ложно (например, нет связи с сервером), запросов нет.
 */
export function useTokenUsage(enabled: boolean) {
  const [state, setState] = useState<Remote<TokenUsage>>(loading());
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    api
      .tokenUsage({ signal: controller.signal })
      .then((usage) => setState(ready(usage)))
      .catch((error) => {
        // Сбой обновления не должен стирать последнее известное значение.
        if (!isAbort(error)) setState((prev) => (prev.status === "ready" ? prev : failed(errorText(error))));
      });
    return () => controller.abort();
  }, [enabled, attempt]);

  const refresh = useCallback(() => setAttempt((n) => n + 1), []);

  const resetsAt = state.status === "ready" ? state.data.resets_at : null;
  useEffect(() => {
    if (resetsAt === null) return;
    const delay = Math.min(Math.max(parseUtc(resetsAt) - Date.now() + 1_000, MIN_RESET_DELAY_MS), MAX_TIMER_MS);
    const timer = setTimeout(refresh, delay);
    return () => clearTimeout(timer);
  }, [resetsAt, refresh]);

  return { state, refresh };
}

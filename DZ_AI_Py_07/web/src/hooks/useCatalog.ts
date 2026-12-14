import { useCallback, useEffect, useState } from "react";

import { api, isAbort, type HealthInfo, type ModelInfo } from "../api";
import { errorText, failed, loading, ready, type Remote } from "../lib/remote";

export interface Catalog {
  health: HealthInfo;
  models: ModelInfo[];
  tickers: string[];
}

/** Загружает справочники сервера (состояние, модели, компании по умолчанию). */
export function useCatalog() {
  const [state, setState] = useState<Remote<Catalog>>(loading());
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const opts = { signal: controller.signal };
    setState(loading());
    Promise.all([api.health(opts), api.models(opts), api.tickers(opts)])
      .then(([health, models, tickers]) => setState(ready({ health, models, tickers })))
      .catch((error) => {
        if (!isAbort(error)) setState(failed(errorText(error)));
      });
    return () => controller.abort();
  }, [attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);
  return { state, reload };
}

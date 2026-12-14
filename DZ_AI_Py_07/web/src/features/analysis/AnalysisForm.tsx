import { useMemo, useState, type FormEvent } from "react";

import { HORIZONS, type Horizon } from "../../api";
import { SegmentedControl } from "../../components/SegmentedControl";
import { Spinner } from "../../components/Spinner";
import type { Catalog } from "../../hooks/useCatalog";
import type { AnalysisParams } from "../../hooks/useAnalysis";
import { MAX_TICKERS, normalizeTicker } from "../../lib/tickers";

interface Props {
  catalog: Catalog;
  running: boolean;
  onSubmit: (params: AnalysisParams) => void;
  onCancel: () => void;
}

const HORIZON_OPTIONS = HORIZONS.map((h) => ({ value: h, label: `${h} дн.` }));

export function AnalysisForm({ catalog, running, onSubmit, onCancel }: Props) {
  const [customTickers, setCustomTickers] = useState<string[]>([]);
  const [selected, setSelected] = useState<Set<string>>(() => new Set(catalog.tickers));
  const [draft, setDraft] = useState("");
  const [draftError, setDraftError] = useState<string | null>(null);
  const [horizon, setHorizon] = useState<Horizon>(10);
  const [models, setModels] = useState<Set<string>>(
    () => new Set(catalog.models.filter((m) => m.available).map((m) => m.name)),
  );

  const allTickers = useMemo(() => [...catalog.tickers, ...customTickers], [catalog.tickers, customTickers]);
  const chosenTickers = allTickers.filter((t) => selected.has(t));
  const canSubmit = chosenTickers.length > 0 && models.size > 0 && !running;

  const toggle = <T,>(set: Set<T>, value: T, apply: (next: Set<T>) => void) => {
    const next = new Set(set);
    if (!next.delete(value)) next.add(value);
    apply(next);
  };

  const addTicker = () => {
    const ticker = normalizeTicker(draft);
    if (!ticker) {
      setDraftError("Допустимы латинские буквы, цифры и символы . - ^ =, до 15 знаков");
      return;
    }
    if (!allTickers.includes(ticker)) {
      if (allTickers.length >= MAX_TICKERS) {
        setDraftError(`Не больше ${MAX_TICKERS} компаний за один расчёт`);
        return;
      }
      setCustomTickers((prev) => [...prev, ticker]);
    }
    setSelected((prev) => new Set(prev).add(ticker));
    setDraft("");
    setDraftError(null);
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (!canSubmit) return;
    onSubmit({
      tickers: chosenTickers,
      horizon,
      models: catalog.models.filter((m) => models.has(m.name)).map((m) => m.name),
    });
  };

  return (
    <form className="card" onSubmit={submit}>
      <h2 className="card__title">Параметры расчёта</h2>
      <div className="form-grid">
        <div className="field">
          <span className="field__label" id="tickers-label">
            Компании
          </span>
          <div className="chips" role="group" aria-labelledby="tickers-label">
            {allTickers.map((ticker) => (
              <label key={ticker} className="chip">
                <input
                  type="checkbox"
                  checked={selected.has(ticker)}
                  onChange={() => toggle(selected, ticker, setSelected)}
                  disabled={running}
                />
                {ticker}
              </label>
            ))}
          </div>
          <div className="add-ticker">
            <input
              className="input"
              value={draft}
              placeholder="Другой тикер, например TSLA"
              aria-label="Добавить тикер"
              aria-invalid={draftError !== null}
              maxLength={15}
              disabled={running}
              onChange={(e) => {
                setDraft(e.target.value);
                setDraftError(null);
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  addTicker();
                }
              }}
            />
            <button type="button" className="btn btn--ghost btn--small" onClick={addTicker} disabled={running || !draft.trim()}>
              Добавить
            </button>
          </div>
          {draftError && <span className="field__hint" style={{ color: "var(--bad)" }}>{draftError}</span>}
        </div>

        <div className="field">
          <span className="field__label">Горизонт прогноза</span>
          <SegmentedControl label="Горизонт" options={HORIZON_OPTIONS} value={horizon} onChange={setHorizon} disabled={running} />
          <span className="field__hint">В торговых днях: выходные и праздники биржи NYSE пропускаются.</span>
        </div>

        <div className="field">
          <span className="field__label" id="models-label">
            Модели
          </span>
          <div className="model-list" role="group" aria-labelledby="models-label">
            {catalog.models.map((model) => (
              <label key={model.name} className={`model-option${model.available ? "" : " is-disabled"}`}>
                <input
                  type="checkbox"
                  checked={models.has(model.name)}
                  disabled={!model.available || running}
                  onChange={() => toggle(models, model.name, setModels)}
                />
                <span>
                  <b>{model.name}</b>
                  <small>
                    {model.description}
                    {model.has_quantiles && " Даёт интервал 10–90%."}
                    {!model.available && " Недоступна: на сервере не установлены её зависимости."}
                  </small>
                </span>
              </label>
            ))}
          </div>
        </div>
      </div>

      <div className="form-actions">
        <button type="submit" className="btn" disabled={!canSubmit}>
          {running && <Spinner label="Идёт расчёт" />}
          {running ? "Идёт расчёт…" : "Рассчитать"}
        </button>
        {running && (
          <button type="button" className="btn btn--ghost" onClick={onCancel}>
            Отменить
          </button>
        )}
        {!running && !canSubmit && <span className="muted">Выберите хотя бы одну компанию и одну модель.</span>}
      </div>
    </form>
  );
}

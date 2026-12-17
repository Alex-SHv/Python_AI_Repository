import type { TokenUsage } from "../api";
import type { Catalog } from "../hooks/useCatalog";
import type { Remote } from "../lib/remote";
import { Spinner } from "./Spinner";
import { TokenMeter } from "./TokenMeter";

interface Props {
  catalog: Remote<Catalog>;
  tokens: Remote<TokenUsage>;
  onRetry: () => void;
  page: "analysis" | "admin";
  onPageChange: (page: "analysis" | "admin") => void;
}

export function Header({ catalog, tokens, onRetry, page, onPageChange }: Props) {
  return (
    <header className="app-header">
      <div className="app-header__inner">
        <div className="brand">
          <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" rx="7" fill="var(--accent)" />
            <path d="M5 22l7-7 5 4 10-11" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <div>
            <h1>Stock Predictor</h1>
            <p>Прогноз цен закрытия акций</p>
          </div>
        </div>

        <nav className="tabs" aria-label="Разделы приложения">
          <button
            type="button"
            className="tab"
            aria-selected={page === "analysis"}
            onClick={() => onPageChange("analysis")}
          >
            Прогнозирование
          </button>

          <button
            type="button"
            className="tab"
            aria-selected={page === "admin"}
            onClick={() => onPageChange("admin")}
          >
            A/B-тестирование
          </button>
        </nav>

        <div className="header-meta">
          <ServerStatus catalog={catalog} onRetry={onRetry} />
          <TokenMeter usage={tokens} />
        </div>
      </div>
    </header>
  );
}

function ServerStatus({ catalog, onRetry }: Pick<Props, "catalog" | "onRetry">) {
  if (catalog.status === "loading") {
    return (
      <span className="status">
        <Spinner /> Подключение к серверу…
      </span>
    );
  }

  if (catalog.status === "error") {
    return (
      <span className="status status--bad">
        <i className="dot" /> Сервер недоступен
        <button type="button" className="link" onClick={onRetry}>
          Повторить
        </button>
      </span>
    );
  }

  const { health } = catalog.data;

  return (
    <span className="status status--ok" title={`Версия сервера ${health.version}`}>
      <i className="dot" /> Сервер работает
    </span>
  );
}

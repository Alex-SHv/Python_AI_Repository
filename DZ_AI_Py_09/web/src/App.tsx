import { useEffect, useRef, useState } from "react";
import { ErrorBanner } from "./components/ErrorBanner";
import { Header } from "./components/Header";
import { Spinner } from "./components/Spinner";
import { AnalysisForm } from "./features/analysis/AnalysisForm";
import { ResultsView } from "./features/analysis/ResultsView";
import { AdminPage } from "./features/admin/AdminPage";
import { useAnalysis } from "./hooks/useAnalysis";
import { useCatalog } from "./hooks/useCatalog";
import { useTokenUsage } from "./hooks/useTokenUsage";

export function App() {
  const { state: catalog, reload } = useCatalog();
  const analysis = useAnalysis();
  const { state: tokens, refresh: refreshTokens } = useTokenUsage(catalog.status === "ready");

  // Расчёт списывает токены: когда он закончился или был отменён, берём с сервера свежий остаток.
  const wasRunning = useRef(false);
  useEffect(() => {
    if (wasRunning.current && !analysis.state.running) refreshTokens();
    wasRunning.current = analysis.state.running;
  }, [analysis.state.running, refreshTokens]);

  const [page, setPage] = useState<"analysis" | "admin">("analysis");

  return (
    <>
      <Header
        catalog={catalog}
        tokens={tokens}
        onRetry={reload}
        page={page}
        onPageChange={setPage}
      />

      <main className="app-main">
        {page === "analysis" && (
          <>
            {catalog.status === "loading" && (
              <div className="card placeholder">
                <Spinner /> Загружаем список моделей и компаний…
              </div>
            )}

            {catalog.status === "error" && (
              <ErrorBanner title="Не удалось подключиться к серверу" onRetry={reload}>
                {catalog.message}. Запустите сервер (<code>python -m stock_server</code> в папке <code>server</code>) и повторите.
              </ErrorBanner>
            )}

            {catalog.status === "ready" && (
              <>
                <AnalysisForm
                  catalog={catalog.data}
                  running={analysis.state.running}
                  onSubmit={analysis.run}
                  onCancel={analysis.cancel}
                />
                <ResultsView state={analysis.state} />
              </>
            )}
          </>
        )}

        {page === "admin" && <AdminPage />}
      </main>

      <footer className="app-footer">
        Прогнозы носят учебный характер и не являются инвестиционной рекомендацией.
      </footer>
    </>
  );
}
import { ErrorBanner } from "./components/ErrorBanner";
import { Header } from "./components/Header";
import { Spinner } from "./components/Spinner";
import { AnalysisForm } from "./features/analysis/AnalysisForm";
import { ResultsView } from "./features/analysis/ResultsView";
import { useAnalysis } from "./hooks/useAnalysis";
import { useCatalog } from "./hooks/useCatalog";

export function App() {
  const { state: catalog, reload } = useCatalog();
  const analysis = useAnalysis();

  return (
    <>
      <Header catalog={catalog} onRetry={reload} />
      <main className="app-main">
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
            <AnalysisForm catalog={catalog.data} running={analysis.state.running} onSubmit={analysis.run} onCancel={analysis.cancel} />
            <ResultsView state={analysis.state} />
          </>
        )}
      </main>
      <footer className="app-footer">Прогнозы носят учебный характер и не являются инвестиционной рекомендацией.</footer>
    </>
  );
}

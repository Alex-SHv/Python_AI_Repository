import { useEffect, useState } from "react";
import { ApiError, StockApiClient } from "../../api";
import type { Experiment, ExperimentAnalytics } from "../../api";

const api = new StockApiClient();

type ForecastVariantStats = {
  forecasts: number;
  average_seconds: number;
};

type AdminAnalytics = ExperimentAnalytics & {
  total_forecasts: number;
  forecast_variants: Record<string, ForecastVariantStats>;
  total_participants: number;
  assignment_variants: Record<string, number>;
};

export function AdminPage() {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [naiveWeight, setNaiveWeight] = useState(50);
  const [chronosWeight, setChronosWeight] = useState(50);

  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [createSuccess, setCreateSuccess] = useState(false);

  const [selectedExperimentId, setSelectedExperimentId] =
    useState<number | null>(null);

  const [analytics, setAnalytics] = useState<AdminAnalytics | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);

  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function loadExperiments() {
      setLoading(true);
      setError(null);

      try {
        const data = await api.experiments({
          signal: controller.signal,
        });

        setExperiments(data);
      } catch (err) {
        if (controller.signal.aborted) return;

        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Не удалось загрузить эксперименты.");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadExperiments();

    return () => controller.abort();
  }, [reloadKey]);

  async function handleDelete(id: number) {
    setDeletingId(id);
    setDeleteError(null);

    try {
      await api.deleteExperiment(id);

      if (selectedExperimentId === id) {
        setSelectedExperimentId(null);
        setAnalytics(null);
      }

      setReloadKey((value) => value + 1);
    } catch (err) {
      if (err instanceof ApiError) {
        setDeleteError(err.message);
      } else {
        setDeleteError("Не удалось удалить эксперимент.");
      }
    } finally {
      setDeletingId(null);
    }
  }

  async function loadAnalytics(id: number) {
    setSelectedExperimentId(id);
    setAnalyticsLoading(true);
    setAnalyticsError(null);
    setAnalytics(null);

    try {
      const data = await api.experimentAnalytics(id);
      setAnalytics(data as AdminAnalytics);
    } catch (err) {
      if (err instanceof ApiError) {
        setAnalyticsError(err.message);
      } else {
        setAnalyticsError("Не удалось загрузить аналитику.");
      }
    } finally {
      setAnalyticsLoading(false);
    }
  }

  function renderMetricChart(
    title: string,
    metric: "average_mae" | "average_rmse" | "average_mape",
    suffix: string = ""
  ) {
    if (!analytics) return null;

    const rows = [
      {
        name: "Naive",
        value: analytics.variants.naive?.[metric],
      },
      {
        name: "Chronos",
        value: analytics.variants.chronos?.[metric],
      },
    ];

    const availableValues = rows
      .map((row) => row.value)
      .filter((value): value is number => value !== undefined);

    const maxValue = Math.max(...availableValues, 1);

    return (
      <div className="card">
        <h4>{title}</h4>

        {rows.map((row) => (
          <div key={row.name} style={{ marginBottom: "16px" }}>
            <div style={{ marginBottom: "5px" }}>
              <strong>{row.name}</strong>
              {" — "}
              {row.value !== undefined
                ? `${row.value.toFixed(4)}${suffix}`
                : "Нет данных"}
            </div>

            {row.value !== undefined && (
              <div
                style={{
                  width: "100%",
                  height: "14px",
                  background: "#e5e7eb",
                  borderRadius: "7px",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${(row.value / maxValue) * 100}%`,
                    height: "100%",
                    background: "#159b78",
                    borderRadius: "7px",
                  }}
                />
              </div>
            )}
          </div>
        ))}
      </div>
    );
  }

  function renderModelConclusion() {
    if (!analytics) return null;

    const naive = analytics.variants.naive;
    const chronos = analytics.variants.chronos;

    if (
      !naive ||
      !chronos ||
      naive.backtests === 0 ||
      chronos.backtests === 0
    ) {
      return (
        <div className="card">
          <h3>Результат A/B-тестирования</h3>
          <p>
            Недостаточно данных для сравнения.
            Обе модели должны иметь хотя бы одно тестирование.
          </p>
        </div>
      );
    }

    const metrics = [
      {
        title: "MAE",
        naive: naive.average_mae,
        chronos: chronos.average_mae,
      },
      {
        title: "RMSE",
        naive: naive.average_rmse,
        chronos: chronos.average_rmse,
      },
      {
        title: "MAPE",
        naive: naive.average_mape,
        chronos: chronos.average_mape,
      },
    ];

    const results = metrics.map((metric) => ({
      ...metric,
      winner:
        metric.naive < metric.chronos
          ? "Naive"
          : metric.chronos < metric.naive
            ? "Chronos"
            : "Ничья",
    }));

    const naiveWins = results.filter(
      (item) => item.winner === "Naive"
    ).length;

    const chronosWins = results.filter(
      (item) => item.winner === "Chronos"
    ).length;

    let conclusion = "Однозначного победителя нет.";

    if (naiveWins === 3) {
      conclusion = "Победитель: Naive.";
    } else if (chronosWins === 3) {
      conclusion = "Победитель: Chronos.";
    }

    return (
      <div className="card">
        <h3>Результат A/B-тестирования</h3>

        <h4>Сравнение метрик</h4>

        {results.map((item) => (
          <p key={item.title}>
            <strong>{item.title}:</strong>{" "}
            Naive — {item.naive.toFixed(4)},{" "}
            Chronos — {item.chronos.toFixed(4)}.
            <br />
            Лучший результат: <strong>{item.winner}</strong>
          </p>
        ))}

        <h4>Общий вывод</h4>
        <p><strong>{conclusion}</strong></p>
      </div>
    );
  }

  return (
    <section className="card">
      <h2 className="card__title">A/B-тестирование</h2>

      <p className="muted">
        Панель управления экспериментами.
      </p>

      <div className="card">
        <h3 className="card__title">Создать эксперимент</h3>

        <form
          onSubmit={async (event) => {
            event.preventDefault();

            if (!name.trim()) {
              setCreateError("Введите название эксперимента.");
              return;
            }

            if (naiveWeight + chronosWeight !== 100) {
              setCreateError(
                "Сумма весов моделей должна равняться 100%."
              );
              return;
            }

            setCreating(true);
            setCreateError(null);
            setCreateSuccess(false);

            try {
              await api.createExperiment({
                name: name.trim(),
                description: description.trim(),
                status: "active",
                config: {
                  variants: {
                    naive: { weight: naiveWeight },
                    chronos: { weight: chronosWeight },
                  },
                },
              });

              setName("");
              setDescription("");
              setNaiveWeight(50);
              setChronosWeight(50);
              setCreateSuccess(true);
              setReloadKey((value) => value + 1);
            } catch (err) {
              if (err instanceof ApiError) {
                setCreateError(err.message);
              } else {
                setCreateError("Не удалось создать эксперимент.");
              }
            } finally {
              setCreating(false);
            }
          }}
        >
          <label>
            Название эксперимента
            <input
              className="input"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Например, Сравнение моделей"
              required
            />
          </label>

          <label>
            Описание
            <input
              className="input"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Описание эксперимента"
            />
          </label>

          <label>
            Вес Naive: {naiveWeight}%
            <input
              type="range"
              min="0"
              max="100"
              value={naiveWeight}
              onChange={(event) => {
                const value = Number(event.target.value);
                setNaiveWeight(value);
                setChronosWeight(100 - value);
              }}
            />
          </label>

          <label>
            Вес Chronos: {chronosWeight}%
            <input
              type="range"
              min="0"
              max="100"
              value={chronosWeight}
              onChange={(event) => {
                const value = Number(event.target.value);
                setChronosWeight(value);
                setNaiveWeight(100 - value);
              }}
            />
          </label>

          <p className="muted">
            Общий вес: {naiveWeight + chronosWeight}%
          </p>

          {createError && (
            <p role="alert" className="error">
              {createError}
            </p>
          )}

          {createSuccess && (
            <p>Эксперимент успешно создан!</p>
          )}

          <button
            type="submit"
            className="btn"
            disabled={creating || !name.trim()}
          >
            {creating ? "Создание..." : "Создать эксперимент"}
          </button>
        </form>
      </div>

      <button
        type="button"
        className="btn"
        onClick={() => setReloadKey((value) => value + 1)}
      >
        Обновить список
      </button>

      {loading && <p>Загрузка экспериментов...</p>}

      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}

      {deleteError && (
        <p role="alert" className="error">
          {deleteError}
        </p>
      )}

      {!loading && !error && experiments.length === 0 && (
        <p className="muted">
          Эксперименты пока не созданы.
        </p>
      )}

      {!loading && !error && experiments.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Название</th>
                <th>Статус</th>
                <th>Naive</th>
                <th>Chronos</th>
                <th>Действия</th>
              </tr>
            </thead>

            <tbody>
              {experiments.map((experiment) => (
                <tr key={experiment.id}>
                  <td>{experiment.id}</td>

                  <td>
                    <strong>{experiment.name}</strong>
                    <br />
                    <span className="muted">
                      {experiment.description}
                    </span>
                  </td>

                  <td>{experiment.status}</td>

                  <td>
                    {experiment.config.variants.naive?.weight ?? 0}%
                  </td>

                  <td>
                    {experiment.config.variants.chronos?.weight ?? 0}%
                  </td>

                  <td>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => loadAnalytics(experiment.id)}
                    >
                      Аналитика
                    </button>

                    {" "}

                    <button
                      type="button"
                      className="btn"
                      disabled={deletingId === experiment.id}
                      onClick={() => {
                        const confirmed = window.confirm(
                          `Удалить эксперимент "${experiment.name}"? Все связанные назначения и события также будут удалены.`
                        );

                        if (confirmed) {
                          handleDelete(experiment.id);
                        }
                      }}
                    >
                      {deletingId === experiment.id
                        ? "Удаление..."
                        : "Удалить"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selectedExperimentId !== null && (
        <div className="card">
          <h3 className="card__title">
            Аналитика эксперимента №{selectedExperimentId}
          </h3>

          {analyticsLoading && <p>Загрузка аналитики...</p>}

          {analyticsError && (
            <p role="alert" className="error">
              {analyticsError}
            </p>
          )}

          {analytics && !analyticsLoading && (
            <>
              <div className="analytics-summary">
                <div className="card">
                  <h4>Всего тестирований</h4>
                  <h2>{analytics.total_backtests}</h2>
                </div>

                <div className="card">
                  <h4>Naive — тестирований</h4>
                  <h2>{analytics.variants.naive?.backtests ?? 0}</h2>
                </div>

                <div className="card">
                  <h4>Chronos — тестирований</h4>
                  <h2>{analytics.variants.chronos?.backtests ?? 0}</h2>
                </div>
              </div>

              <h4>Сравнение моделей — бэктестирование</h4>

              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Метрика</th>
                      <th>Naive</th>
                      <th>Chronos</th>
                    </tr>
                  </thead>

                  <tbody>
                    <tr>
                      <td>Количество тестирований</td>
                      <td>
                        {analytics.variants.naive?.backtests ?? "Нет данных"}
                      </td>
                      <td>
                        {analytics.variants.chronos?.backtests ?? "Нет данных"}
                      </td>
                    </tr>

                    <tr>
                      <td>Средний MAE</td>
                      <td>
                        {analytics.variants.naive
                          ? analytics.variants.naive.average_mae.toFixed(4)
                          : "Нет данных"}
                      </td>
                      <td>
                        {analytics.variants.chronos
                          ? analytics.variants.chronos.average_mae.toFixed(4)
                          : "Нет данных"}
                      </td>
                    </tr>

                    <tr>
                      <td>Средний RMSE</td>
                      <td>
                        {analytics.variants.naive
                          ? analytics.variants.naive.average_rmse.toFixed(4)
                          : "Нет данных"}
                      </td>
                      <td>
                        {analytics.variants.chronos
                          ? analytics.variants.chronos.average_rmse.toFixed(4)
                          : "Нет данных"}
                      </td>
                    </tr>

                    <tr>
                      <td>Средний MAPE</td>
                      <td>
                        {analytics.variants.naive
                          ? analytics.variants.naive.average_mape.toFixed(4) + "%"
                          : "Нет данных"}
                      </td>
                      <td>
                        {analytics.variants.chronos
                          ? analytics.variants.chronos.average_mape.toFixed(4) + "%"
                          : "Нет данных"}
                      </td>
                    </tr>

                    <tr>
                      <td>Среднее время (сек.)</td>
                      <td>
                        {analytics.variants.naive
                          ? analytics.variants.naive.average_seconds.toFixed(6)
                          : "Нет данных"}
                      </td>
                      <td>
                        {analytics.variants.chronos
                          ? analytics.variants.chronos.average_seconds.toFixed(6)
                          : "Нет данных"}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <h3 className="card__title">
                Обычные прогнозы и распределение участников
              </h3>

              <div className="analytics-summary">
                <div className="card">
                  <h4>Всего прогнозов</h4>
                  <h2>{analytics.total_forecasts}</h2>
                </div>

                <div className="card">
                  <h4>Всего участников</h4>
                  <h2>{analytics.total_participants}</h2>
                </div>
              </div>

              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Показатель</th>
                      <th>Naive</th>
                      <th>Chronos</th>
                    </tr>
                  </thead>

                  <tbody>
                    <tr>
                      <td>Количество прогнозов</td>
                      <td>
                        {analytics.forecast_variants.naive?.forecasts ?? 0}
                      </td>
                      <td>
                        {analytics.forecast_variants.chronos?.forecasts ?? 0}
                      </td>
                    </tr>

                    <tr>
                      <td>Среднее время прогноза (сек.)</td>
                      <td>
                        {analytics.forecast_variants.naive
                          ? analytics.forecast_variants.naive.average_seconds.toFixed(4)
                          : "Нет данных"}
                      </td>
                      <td>
                        {analytics.forecast_variants.chronos
                          ? analytics.forecast_variants.chronos.average_seconds.toFixed(4)
                          : "Нет данных"}
                      </td>
                    </tr>

                    <tr>
                      <td>Назначено участников</td>
                      <td>
                        {analytics.assignment_variants.naive ?? 0}
                      </td>
                      <td>
                        {analytics.assignment_variants.chronos ?? 0}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <h3 className="card__title">
                Графическое сравнение моделей
              </h3>

              <div className="analytics-charts">
                {renderMetricChart(
                  "MAE — средняя абсолютная ошибка",
                  "average_mae"
                )}

                {renderMetricChart(
                  "RMSE — среднеквадратичная ошибка",
                  "average_rmse"
                )}

                {renderMetricChart(
                  "MAPE — средняя процентная ошибка",
                  "average_mape",
                  "%"
                )}
              </div>

              {renderModelConclusion()}
            </>
          )}
        </div>
      )}
    </section>
  );
}

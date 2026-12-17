/**
 * HTTP-клиент к серверу Stock Predictor.
 * Сетевые детали и разбор ошибок сосредоточены здесь; остальной код получает типизированные объекты
 * и ловит единственный тип ошибки — ApiError.
 */

import type { BacktestReport, ForecastResult, HealthInfo, Horizon, ModelInfo, TokenUsage } from "./types";

export const API_PREFIX = "/api/v1";

/** Сервер недоступен, вернул ошибку или ответ не в формате контракта. */
export class ApiError extends Error {
  readonly status: number | null;

  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export interface RequestOptions {
  signal?: AbortSignal;
}

export interface StockApiClientOptions {
  /** Базовый адрес сервера без завершающего «/». Пусто — тот же адрес, что у сайта. */
  baseUrl?: string;
  /** Подмена fetch: нужна тестам. */
  fetchImpl?: typeof fetch;
}

export class StockApiClient {
  private readonly baseUrl: string;
  private readonly fetchImpl: typeof fetch;

  constructor({ baseUrl = "", fetchImpl }: StockApiClientOptions = {}) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.fetchImpl = fetchImpl ?? ((...args) => fetch(...args));
  }

  // --- справочники ---

  health(opts?: RequestOptions): Promise<HealthInfo> {
    return this.request<HealthInfo>("GET", "/health", undefined, opts);
  }

  async models(opts?: RequestOptions): Promise<ModelInfo[]> {
    const body = await this.request<{ models: ModelInfo[] }>("GET", "/models", undefined, opts);
    return body.models;
  }

  async tickers(opts?: RequestOptions): Promise<string[]> {
    const body = await this.request<{ tickers: string[] }>("GET", "/tickers", undefined, opts);
    return body.tickers;
  }

  /** Остаток суточной квоты токенов. Учёт ведётся по IP клиента, как и у запросов расчёта. */
  tokenUsage(opts?: RequestOptions): Promise<TokenUsage> {
    return this.request<TokenUsage>("GET", "/tokens/usage", undefined, opts);
  }

  // --- расчёты ---

  forecast(ticker: string, horizon: Horizon, models: readonly string[] = [], opts?: RequestOptions) {
    return this.request<ForecastResult>("POST", "/forecasts", { ticker, horizon, models }, opts);
  }

  backtest(ticker: string, horizon: Horizon, models: readonly string[] = [], opts?: RequestOptions) {
    return this.request<BacktestReport>("POST", "/backtests", { ticker, horizon, models }, opts);
  }

  // --- A/B Testing Admin ---

  experiments(opts?: RequestOptions) {
    return this.request<import("./types").Experiment[]>(
      "GET",
      "/admin/experiments",
      undefined,
      opts
    );
  }

  createExperiment(
    data: import("./types").ExperimentCreate,
    opts?: RequestOptions
  ) {
    return this.request<import("./types").Experiment>(
      "POST",
      "/admin/experiments",
      data,
      opts
    );
  }

  updateExperiment(
    id: number,
    data: Partial<import("./types").ExperimentCreate>,
    opts?: RequestOptions
  ) {
    return this.request<import("./types").Experiment>(
      "PUT",
      `/admin/experiments/${id}`,
      data,
      opts
    );
  }

  deleteExperiment(id: number, opts?: RequestOptions) {
    return this.request<{ message: string; id: number }>(
      "DELETE",
      `/admin/experiments/${id}`,
      undefined,
      opts
    );
  }

  experimentAnalytics(id: number, opts?: RequestOptions) {
    return this.request<import("./types").ExperimentAnalytics>(
      "GET",
      `/experiments/${id}/analytics`,
      undefined,
      opts
    );
  }

  // --- внутреннее ---

  private async request<T>(method: string, path: string, body?: unknown, opts: RequestOptions = {}): Promise<T> {
    const url = `${this.baseUrl}${API_PREFIX}${path}`;
    let response: Response;
    try {
      response = await this.fetchImpl(url, {
        method,
        signal: opts.signal,
        headers: body === undefined ? undefined : { "Content-Type": "application/json" },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (error) {
      if (isAbort(error)) throw error; // отмена — не ошибка сервера, её обрабатывает вызывающий код
      const where = this.baseUrl || "текущему адресу";
      throw new ApiError(`сервер недоступен (запрос к ${where}): проверьте, что он запущен`);
    }

    if (!response.ok) {
      throw new ApiError(await errorMessage(response), response.status);
    }
    try {
      return (await response.json()) as T;
    } catch {
      throw new ApiError("сервер вернул ответ, который не является JSON", response.status);
    }
  }
}

export function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

/** Достаёт понятный текст из {"detail": "..."} или списка ошибок валидации FastAPI. */
async function errorMessage(response: Response): Promise<string> {
  const text = await response.text().catch(() => "");
  let detail: unknown;
  try {
    detail = (JSON.parse(text) as { detail?: unknown }).detail;
  } catch {
    return `HTTP ${response.status}: ${text.slice(0, 200) || response.statusText}`;
  }
  if (Array.isArray(detail)) {
    return detail
      .map((err: { loc?: unknown[]; msg?: string }) => {
        const where = (err.loc ?? []).filter((part) => part !== "body").join(".");
        return where ? `${where}: ${err.msg ?? ""}` : (err.msg ?? "");
      })
      .join("; ");
  }
  return typeof detail === "string" ? detail : `HTTP ${response.status}`;
}
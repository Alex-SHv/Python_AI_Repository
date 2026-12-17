import { describe, expect, it, vi } from "vitest";

import { ApiError, StockApiClient } from "./client";

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

const makeClient = (impl: typeof fetch, baseUrl = "") => new StockApiClient({ baseUrl, fetchImpl: impl });

describe("StockApiClient", () => {
  it("запрашивает справочники по префиксу /api/v1", async () => {
    const fetchImpl = vi.fn(async () => json({ tickers: ["AAPL"] }));
    const tickers = await makeClient(fetchImpl as unknown as typeof fetch, "http://srv:8000/").tickers();
    expect(tickers).toEqual(["AAPL"]);
    expect(fetchImpl).toHaveBeenCalledWith("http://srv:8000/api/v1/tickers", expect.objectContaining({ method: "GET" }));
  });

  it("запрашивает остаток токенов", async () => {
    const usage = { enabled: true, daily_limit: 200, used: 7, remaining: 193 };
    const fetchImpl = vi.fn(async () => json(usage));
    const result = await makeClient(fetchImpl as unknown as typeof fetch).tokenUsage();
    expect(result).toEqual(usage);
    expect(fetchImpl).toHaveBeenCalledWith("/api/v1/tokens/usage", expect.objectContaining({ method: "GET" }));
  });

  it("отправляет POST с JSON-телом", async () => {
    const fetchImpl = vi.fn(async () => json({ ticker: "NVDA" }));
    await makeClient(fetchImpl as unknown as typeof fetch).forecast("NVDA", 5, ["Naive"]);
    const [url, init] = fetchImpl.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/v1/forecasts");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ ticker: "NVDA", horizon: 5, models: ["Naive"] });
    expect(init.headers).toEqual({ "Content-Type": "application/json" });
  });

  it("берёт текст ошибки из detail и сохраняет статус", async () => {
    const impl = (async () => json({ detail: "нет данных по тикеру" }, 404)) as unknown as typeof fetch;
    await expect(makeClient(impl).forecast("ZZZ", 5)).rejects.toMatchObject({
      name: "ApiError",
      message: "нет данных по тикеру",
      status: 404,
    });
  });

  it("собирает ошибки валидации FastAPI в одну строку", async () => {
    const detail = [{ loc: ["body", "horizon"], msg: "Input should be 5, 10 or 30" }];
    const impl = (async () => json({ detail }, 422)) as unknown as typeof fetch;
    await expect(makeClient(impl).backtest("AAPL", 5)).rejects.toThrow("horizon: Input should be 5, 10 or 30");
  });

  it("превращает сетевой сбой в ApiError", async () => {
    const impl = (async () => {
      throw new TypeError("Failed to fetch");
    }) as unknown as typeof fetch;
    const error = await makeClient(impl).health().catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBeNull();
    expect(error.message).toContain("сервер недоступен");
  });

  it("не оборачивает отмену запроса в ApiError", async () => {
    const impl = (async () => {
      throw new DOMException("aborted", "AbortError");
    }) as unknown as typeof fetch;
    const error = await makeClient(impl).health().catch((e) => e);
    expect(error).not.toBeInstanceOf(ApiError);
    expect(error.name).toBe("AbortError");
  });

  it("сообщает, если ответ — не JSON", async () => {
    const impl = (async () => new Response("<html>", { status: 200 })) as unknown as typeof fetch;
    await expect(makeClient(impl).health()).rejects.toThrow("не является JSON");
  });

  it("для ответа с ошибкой без JSON показывает статус", async () => {
    const impl = (async () => new Response("Bad Gateway", { status: 502 })) as unknown as typeof fetch;
    await expect(makeClient(impl).health()).rejects.toThrow("HTTP 502: Bad Gateway");
  });
});

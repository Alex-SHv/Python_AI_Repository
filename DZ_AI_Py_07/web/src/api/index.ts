import { StockApiClient } from "./client";

export * from "./client";
export * from "./types";

/** Единственный экземпляр клиента для приложения. Адрес задаётся при сборке (см. .env.example). */
export const api = new StockApiClient({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "" });

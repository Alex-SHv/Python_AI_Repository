/** Состояние загружаемых данных: загрузка, готово, ошибка. */

export type Remote<T> =
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; message: string };

export const loading = <T,>(): Remote<T> => ({ status: "loading" });
export const ready = <T,>(data: T): Remote<T> => ({ status: "ready", data });
export const failed = <T,>(message: string): Remote<T> => ({ status: "error", message });
export const errorText = (error: unknown): string => (error instanceof Error ? error.message : String(error));

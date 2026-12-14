/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Базовый адрес API; пусто — тот же адрес, что у сайта. */
  readonly VITE_API_BASE_URL?: string;
}

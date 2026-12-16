/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// В режиме разработки запросы /api/* проксируются на сервер: браузер видит один адрес,
// поэтому CORS не нужен. Адрес сервера меняется переменной VITE_API_PROXY (см. .env.example).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        "/api": { target: env.VITE_API_PROXY || "http://127.0.0.1:8000", changeOrigin: true },
      },
    },
    test: { environment: "node", include: ["src/**/*.test.ts"] },
  };
});

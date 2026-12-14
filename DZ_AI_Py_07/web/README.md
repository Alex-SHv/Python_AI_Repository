# Stock Predictor — веб-клиент

React 19 + TypeScript + Vite. Графики нарисованы собственным SVG-компонентом, других зависимостей времени выполнения нет.

## Команды

| Команда | Что делает |
|---|---|
| `npm install` | ставит зависимости |
| `npm run dev` | dev-сервер на http://localhost:5173 с проксированием `/api` на сервер |
| `npm run build` | проверка типов и сборка в `dist/` |
| `npm run preview` | предпросмотр собранной версии |
| `npm run typecheck` | только проверка типов |
| `npm test` | тесты (Vitest) |

Нужен Node.js 20 или новее. Перед запуском поднимите сервер: `cd ../server && SP_DATA_SOURCE=synthetic python -m stock_server`.

## Настройки (`.env`, образец — `.env.example`)

- `VITE_API_PROXY` — куда dev-сервер проксирует `/api` (по умолчанию `http://127.0.0.1:8000`).
- `VITE_API_BASE_URL` — адрес API в собранном сайте, если он отличается от адреса сайта. Тогда на сервере задайте `SP_CORS_ORIGINS`.

## Структура

Описана в [../docs/architecture.md](../docs/architecture.md), раздел 4. Коротко: `api/` — контракт и HTTP, `hooks/` — состояние запросов, `lib/` — чистая логика с тестами, `components/` — общий интерфейс и график, `features/analysis/` — экраны.

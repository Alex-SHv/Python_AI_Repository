# Stock Predictor

Прогноз цен закрытия акций (AAPL, MSFT, NVDA по умолчанию): сервер считает, веб-клиент показывает.

```
server/   REST API (FastAPI): котировки, модели, бэктест
web/      веб-клиент (React + TypeScript + Vite): форма, графики, бэктест, CSV
docs/     architecture.md и отчёт по практической работе
```

## Сервер

```bash
cd server
pip install -r requirements.txt          # Chronos-Bolt по желанию: requirements-chronos.txt
SP_DATA_SOURCE=synthetic python -m stock_server   # без интернета; по умолчанию yfinance
# документация API: http://127.0.0.1:8000/docs
```

Настройки — переменные окружения:

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `SP_HOST`, `SP_PORT` | `127.0.0.1`, `8000` | адрес сервера |
| `SP_DATA_SOURCE` | `yfinance` | `yfinance` или `synthetic` |
| `SP_TICKERS` | `AAPL,MSFT,NVDA` | компании по умолчанию |
| `SP_HISTORY_YEARS` | `3` | глубина истории |
| `SP_CACHE_TTL` | `21600` | время жизни кэша котировок, с |
| `SP_CHRONOS_MODEL` | `amazon/chronos-bolt-small` | модель Chronos |
| `SP_CHRONOS_DEVICE` | `cpu` | устройство для Chronos |
| `SP_BACKTEST_CUTS`, `SP_BACKTEST_STEP` | `7`, `5` | параметры бэктеста |
| `SP_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | адреса веб-клиента, которым разрешены запросы из браузера; пусто — CORS выключен |

## Веб-клиент

Нужен Node.js 20+.

```bash
cd web
npm install
npm run dev            # http://localhost:5173
```

Сервер должен быть запущен на `127.0.0.1:8000`: dev-сервер Vite проксирует на него запросы `/api/*`. Другой адрес задаётся в `web/.env` (см. `web/.env.example`).

Сборка для публикации: `npm run build` создаёт статический сайт в `web/dist`. Если он лежит на другом адресе, чем сервер, укажите `VITE_API_BASE_URL` при сборке, а на сервере — `SP_CORS_ORIGINS` с адресом сайта.

Подробности — в [web/README.md](web/README.md).

## Тесты

```bash
cd server && pip install -r requirements-dev.txt && pytest
cd web && npm install && npm test
```

Подробности устройства — в [docs/architecture.md](docs/architecture.md).

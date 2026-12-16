"""Запуск сервера из командной строки: python -m stock_server"""

import logging

import uvicorn

from .config import Settings



def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = Settings.from_env()
    uvicorn.run("stock_server.main:app", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()

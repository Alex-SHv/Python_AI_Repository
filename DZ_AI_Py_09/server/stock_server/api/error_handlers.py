from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..errors import StockServerError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StockServerError)
    async def _handle_domain_error(request: Request, exc: StockServerError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc)},
            headers=exc.headers,
        )

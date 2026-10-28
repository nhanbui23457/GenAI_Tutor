from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import Error as PsycopgError


class APIError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message
        super().__init__(code)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            content={"detail": {"code": exc.code, "message": exc.message}},
            headers={"WWW-Authenticate": "Bearer"} if exc.status == 401 else {},
        )

    @app.exception_handler(PsycopgError)
    async def database_error_handler(request: Request, exc: PsycopgError) -> JSONResponse:
        # Never expose DSNs, SQL or account data in driver diagnostics.
        return JSONResponse(status_code=503, content={"detail": {
            "code": "database_unavailable", "message": "Dịch vụ dữ liệu tạm thời không khả dụng."
        }})

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Default validation responses may echo a password/token in the invalid input.
        errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": errors})

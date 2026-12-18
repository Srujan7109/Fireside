from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.errors import (
    AppError,
    ConflictError,
    DuplicateError,
    ForbiddenError,
    InvalidTransitionError,
    NotFoundError,
    ValidationError,
)


_ERRORS: tuple[tuple[type[AppError], int, str], ...] = (
    (ValidationError, 422, "validation_error"),
    (NotFoundError, 404, "not_found"),
    (ForbiddenError, 403, "forbidden"),
    (ConflictError, 409, "conflict"),
    (DuplicateError, 409, "duplicate"),
    (InvalidTransitionError, 409, "invalid_transition"),
    (AppError, 400, "application_error"),
)


def register_exception_handlers(app: FastAPI) -> None:
    for error_type, status_code, code in _ERRORS:
        async def handle(request: Request, exc: AppError, *, _status: int = status_code, _code: str = code) -> JSONResponse:
            return JSONResponse(status_code=_status, content={"error": _code, "message": str(exc)})

        app.add_exception_handler(error_type, handle)

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content={"error": "internal_server_error", "message": "An unexpected error occurred."})

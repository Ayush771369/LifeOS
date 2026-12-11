"""Domain exceptions and HTTP error handlers."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError


class AppError(Exception):
    """Base application error mapped to a structured HTTP JSON response."""

    status_code: int = 400
    code: str = "app_error"

    def __init__(self, detail: str, status_code: int | None = None, code: str | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code
        if code is not None:
            self.code = code


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    """Raised when an operation conflicts with current resource state."""

    status_code = 409
    code = "conflict"


class ValidationError(AppError):
    """Raised when domain or query input validation fails."""

    status_code = 422
    code = "validation_error"


class SchemaVersionError(RuntimeError):
    """Raised when an existing SQLite database schema version is incompatible."""


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON exception handlers to the FastAPI application."""

    @app.exception_handler(AppError)
    def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "code": exc.code},
        )

    @app.exception_handler(IntegrityError)
    def handle_integrity_error(_request: Request, exc: IntegrityError) -> JSONResponse:
        raw_msg = str(exc.orig).lower() if exc.orig is not None else str(exc).lower()
        if "foreign key constraint failed" in raw_msg:
            return JSONResponse(
                status_code=422,
                content={"detail": "Referenced resource does not exist.", "code": "invalid_reference"},
            )
        if "unique constraint failed" in raw_msg:
            return JSONResponse(
                status_code=409,
                content={"detail": "Resource already exists.", "code": "conflict"},
            )
        return JSONResponse(
            status_code=422,
            content={"detail": "Database integrity constraint violated.", "code": "integrity_error"},
        )

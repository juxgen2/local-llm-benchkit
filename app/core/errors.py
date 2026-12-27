"""Stable API error envelope (spec 9.3).

Every API error is rendered as::

    {"error": {"code": ..., "message": ..., "field": ...,
               "retryable": ..., "request_id": ...}}

``field`` is omitted when not relevant.
"""

import uuid
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class ApiError(Exception):
    """Domain error carrying a stable machine-readable code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        field: str | None = None,
        retryable: bool = False,
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.field = field
        self.retryable = retryable
        self.errors = errors


def _envelope(
    request: Request, status_code: int, code: str, message: str, **extra: Any
) -> JSONResponse:
    payload: dict[str, Any] = {
        "code": code,
        "message": message,
        "retryable": extra.get("retryable", False),
        "request_id": str(uuid.uuid4()),
    }
    if extra.get("field"):
        payload["field"] = extra["field"]
    if extra.get("errors"):
        payload["errors"] = extra["errors"]
    return JSONResponse(status_code=status_code, content={"error": payload})


def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return _envelope(
        request,
        exc.status_code,
        exc.code,
        exc.message,
        field=exc.field,
        retryable=exc.retryable,
        errors=exc.errors,
    )


def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    if request.url.path.startswith("/api/"):
        codes = {400: "bad_request", 404: "not_found", 409: "conflict", 422: "validation_error"}
        return _envelope(
            request, exc.status_code, codes.get(exc.status_code, "http_error"), str(exc.detail)
        )
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    field = None
    if errors and isinstance(errors[0], dict) and errors[0].get("loc"):
        field = ".".join(str(part) for part in errors[0]["loc"] if part != "body")
    return _envelope(request, 422, "validation_error", "Invalid request data", field=field or None)

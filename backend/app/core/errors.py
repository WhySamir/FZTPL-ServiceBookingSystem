from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import request_id_var

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 400
    code = "BAD_REQUEST"
    default_message = "Request could not be processed."

    def __init__(self, message: str | None = None, *, code: str | None = None, fields: list[dict] | None = None) -> None:
        super().__init__(message or self.default_message)
        self.message = message or self.default_message
        if code:
            self.code = code
        self.fields = fields


class BadRequestError(AppError):
    status_code = 400
    code = "BAD_REQUEST"


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"


def error_body(code: str, message: str, fields: list[dict] | None = None) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "fields": fields or [],
            "request_id": request_id_var.get(),
        }
    }


def error_response(
    status_code: int, code: str, message: str, fields: list[dict] | None = None, headers: dict | None = None
) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=error_body(code, message, fields), headers=headers)


INTEGRITY_CODES = {
    "uq_users_email": ("EMAIL_EXISTS", "That email is already registered."),
    "uq_services_name": ("SERVICE_NAME_EXISTS", "A service with that name already exists."),
    "uq_bookings_active_slot": ("SLOT_UNAVAILABLE", "That service is already booked for this time slot."),
}


def _constraint_name(exc: IntegrityError) -> str | None:
    diag = getattr(getattr(exc, "orig", None), "diag", None)
    name = getattr(diag, "constraint_name", None)
    if name:
        return name
    text = str(getattr(exc, "orig", exc))
    for candidate in INTEGRITY_CODES:
        if candidate in text:
            return candidate
    return None


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return error_response(exc.status_code, exc.code, exc.message, exc.fields, headers)


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    fields = []
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", []) if part not in {"body", "query", "path"}]
        fields.append({"field": ".".join(location) or "body", "message": error.get("msg", "Invalid value")})
    return error_response(422, "VALIDATION_ERROR", "Request validation failed.", fields)


async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 403: "FORBIDDEN", 401: "UNAUTHORIZED"}.get(
        exc.status_code, "HTTP_ERROR"
    )
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return error_response(exc.status_code, code, detail)


async def integrity_error_handler(_: Request, exc: IntegrityError) -> JSONResponse:
    name = _constraint_name(exc)
    if name in INTEGRITY_CODES:
        code, message = INTEGRITY_CODES[name]
        return error_response(409, code, message)
    # Anything else is a bug, not a user conflict: never disguise it as a 409.
    logger.exception("unhandled integrity error")
    return error_response(500, "INTERNAL_ERROR", "An unexpected error occurred.")


async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled exception: %s", exc)
    return error_response(500, "INTERNAL_ERROR", "An unexpected error occurred.")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

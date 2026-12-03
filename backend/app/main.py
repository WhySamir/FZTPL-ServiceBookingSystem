from __future__ import annotations

import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import AppError, register_exception_handlers
from app.core.logging import RequestIDMiddleware, configure_logging
from app.db.session import get_db
from app.schemas.common import ErrorResponse

logger = logging.getLogger(__name__)


class NotReadyError(AppError):
    status_code = 503
    code = "NOT_READY"


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title="Service Booking and Order Management API",
        version="0.1.0",
        description=(
            "Mini service booking platform. Customers browse services and book them; "
            "admins manage services and oversee every booking. "
            "Browser authentication uses HttpOnly cookies set by `/api/v1/auth/login`; "
            "use the cookie-based session flow and a trusted Origin for state-changing requests."
        ),
        openapi_url="/openapi.json",
        docs_url="/docs",
    )

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health", tags=["Health"], summary="Liveness probe")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get(
        "/health/ready",
        tags=["Health"],
        summary="Readiness probe (database round-trip)",
        responses={503: {"model": ErrorResponse}},
    )
    def readiness(db: Session = Depends(get_db)) -> dict[str, str]:
        try:
            db.execute(text("SELECT 1"))
        except Exception as exc:  # pragma: no cover - only when the DB is down
            logger.warning("readiness check failed: %s", exc)
            raise NotReadyError("Database is not reachable.") from exc
        return {"status": "ready"}

    return app


app = create_app()

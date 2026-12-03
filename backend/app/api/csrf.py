from __future__ import annotations

from fastapi import Request

from app.core.config import get_settings
from app.core.errors import ForbiddenError

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
COOKIE_SESSION_PATHS = frozenset(
    {
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/logout-all",
    }
)


def require_trusted_origin(request: Request) -> None:
    """Reject cross-origin unsafe requests that can establish or use cookie auth."""
    if request.method.upper() in SAFE_METHODS:
        return

    uses_cookie_auth = any(name in request.cookies for name in ("access_token", "refresh_token"))
    is_session_endpoint = request.url.path in COOKIE_SESSION_PATHS
    if not uses_cookie_auth and not is_session_endpoint:
        return

    origin = request.headers.get("origin")
    if origin not in get_settings().cors_origin_list:
        raise ForbiddenError("Request origin is not allowed.", code="CSRF_ORIGIN_INVALID")

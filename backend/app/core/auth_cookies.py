from __future__ import annotations

from fastapi import Response

from app.core.config import Settings
from app.schemas.token import TokenPair

ACCESS_COOKIE_NAME = "access_token"
REFRESH_COOKIE_NAME = "refresh_token"

ACCESS_COOKIE_PATH = "/api/v1"
REFRESH_COOKIE_PATH = "/api/v1/auth"
COOKIE_SAME_SITE = "lax"


def set_auth_cookies(response: Response, pair: TokenPair, settings: Settings) -> None:
    """Set host-only access and refresh cookies with the configured security policy."""
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=pair.access_token,
        max_age=pair.expires_in,
        path=ACCESS_COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=COOKIE_SAME_SITE,
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=pair.refresh_token,
        max_age=pair.refresh_expires_in,
        path=REFRESH_COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=COOKIE_SAME_SITE,
    )


def clear_auth_cookies(response: Response, settings: Settings) -> None:
    """Expire both cookies using the same paths and security attributes as issuance."""
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path=ACCESS_COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=COOKIE_SAME_SITE,
    )
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=COOKIE_SAME_SITE,
    )

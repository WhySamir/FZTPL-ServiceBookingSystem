from __future__ import annotations

from http.cookies import SimpleCookie

from starlette.responses import Response

from app.core.auth_cookies import ACCESS_COOKIE_NAME, REFRESH_COOKIE_NAME, set_auth_cookies
from app.core.config import Settings
from app.schemas.token import TokenPair


def _cookies(response: Response) -> SimpleCookie:
    cookies = SimpleCookie()
    for header in response.headers.getlist("set-cookie"):
        cookies.load(header)
    return cookies


def test_auth_cookie_paths_http_only_and_same_site() -> None:
    settings = Settings(_env_file=None, ENVIRONMENT="local", COOKIE_SECURE=None)
    pair = TokenPair(
        access_token="access-value",
        refresh_token="refresh-value",
        expires_in=1800,
        refresh_expires_in=1_209_600,
    )
    response = Response()

    set_auth_cookies(response, pair, settings)

    cookies = _cookies(response)
    access = cookies[ACCESS_COOKIE_NAME]
    refresh = cookies[REFRESH_COOKIE_NAME]
    assert access.value == "access-value"
    assert access["httponly"]
    assert access["path"] == "/api/v1"
    assert access["samesite"] == "lax"
    assert access["max-age"] == "1800"
    assert not access["secure"]
    assert not access["domain"]
    assert refresh.value == "refresh-value"
    assert refresh["httponly"]
    assert refresh["path"] == "/api/v1/auth"
    assert refresh["samesite"] == "lax"
    assert refresh["max-age"] == "1209600"
    assert not refresh["secure"]
    assert not refresh["domain"]


def test_cookie_secure_defaults_by_environment_and_can_be_overridden() -> None:
    assert Settings(_env_file=None, ENVIRONMENT="local", COOKIE_SECURE=None).cookie_secure is False
    assert Settings(_env_file=None, ENVIRONMENT="test", COOKIE_SECURE=None).cookie_secure is False
    production_secret = "p" * 32
    assert Settings(
        _env_file=None,
        ENVIRONMENT="production",
        JWT_SECRET_KEY=production_secret,
        COOKIE_SECURE=None,
    ).cookie_secure is True
    assert Settings(
        _env_file=None,
        ENVIRONMENT="production",
        JWT_SECRET_KEY=production_secret,
        COOKIE_SECURE=False,
    ).cookie_secure is False
    assert Settings(_env_file=None, ENVIRONMENT="local", COOKIE_SECURE=True).cookie_secure is True

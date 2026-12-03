from __future__ import annotations

import datetime as dt
from http.cookies import SimpleCookie

import jwt
import pytest

from app.core.auth_cookies import ACCESS_COOKIE_NAME, REFRESH_COOKIE_NAME
from app.core.config import get_settings
from app.core.security import create_access_token
from app.models.enums import Role
from tests.conftest import login_headers, make_user

TRUSTED_ORIGIN = "http://localhost:5173"


def _cookie_value(headers: dict[str, str], name: str) -> str:
    cookies = SimpleCookie()
    cookies.load(headers["Cookie"])
    return cookies[name].value


def _cookie_headers(*, access: str | None = None, refresh: str | None = None, origin: str | None = TRUSTED_ORIGIN):
    headers: dict[str, str] = {}
    if origin is not None:
        headers["Origin"] = origin
    pairs = []
    if access:
        pairs.append(f"{ACCESS_COOKIE_NAME}={access}")
    if refresh:
        pairs.append(f"{REFRESH_COOKIE_NAME}={refresh}")
    if pairs:
        headers["Cookie"] = "; ".join(pairs)
    return headers


def _assert_cookies_expired(response) -> None:
    cookies = SimpleCookie()
    for header in response.headers.get_list("set-cookie"):
        cookies.load(header)
    assert cookies[ACCESS_COOKIE_NAME]["path"] == "/api/v1"
    assert cookies[ACCESS_COOKIE_NAME]["max-age"] == "0"
    assert cookies[REFRESH_COOKIE_NAME]["path"] == "/api/v1/auth"
    assert cookies[REFRESH_COOKIE_NAME]["max-age"] == "0"


def test_register_login_and_me(client) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "New.User@Example.com", "full_name": "New User", "password": "Password123!"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new.user@example.com"  # stored lowercase
    assert body["role"] == "CUSTOMER"

    session = login_headers(client, "New.User@Example.com", "Password123!")
    me = client.get("/api/v1/auth/me", headers=session)
    assert me.status_code == 200
    assert me.json()["role"] == "CUSTOMER"
    assert me.json()["id"] == body["id"]


def test_login_sets_http_only_cookies_and_omits_tokens_from_json(client, db) -> None:
    user = make_user(db, email="cookie-login@example.com")
    response = client.post(
        "/api/v1/auth/login",
        data={"username": user.email, "password": "Password123!"},
        headers={"Origin": TRUSTED_ORIGIN},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(user.id)
    assert "access_token" not in response.json()
    assert "refresh_token" not in response.json()
    assert response.cookies.get(ACCESS_COOKIE_NAME)
    assert response.cookies.get(REFRESH_COOKIE_NAME)

    cookies = SimpleCookie()
    for header in response.headers.get_list("set-cookie"):
        cookies.load(header)
    assert cookies[ACCESS_COOKIE_NAME]["httponly"]
    assert cookies[ACCESS_COOKIE_NAME]["path"] == "/api/v1"
    assert cookies[ACCESS_COOKIE_NAME]["samesite"] == "lax"
    assert cookies[REFRESH_COOKIE_NAME]["httponly"]
    assert cookies[REFRESH_COOKIE_NAME]["path"] == "/api/v1/auth"
    assert cookies[REFRESH_COOKIE_NAME]["samesite"] == "lax"


def test_access_cookie_authenticates_me_without_bearer(client, db) -> None:
    user = make_user(db, email="cookie-me@example.com")
    session = login_headers(client, user.email, "Password123!")

    response = client.get("/api/v1/auth/me", headers=session)

    assert response.status_code == 200
    assert response.json()["id"] == str(user.id)


@pytest.mark.parametrize("origin", [None, "https://attacker.example"])
def test_login_rejects_missing_or_untrusted_origin(client, db, origin: str | None) -> None:
    user = make_user(db, email=f"origin-login-{origin is not None}@example.com")
    headers = {} if origin is None else {"Origin": origin}

    response = client.post(
        "/api/v1/auth/login",
        data={"username": user.email, "password": "Password123!"},
        headers=headers,
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_ORIGIN_INVALID"


@pytest.mark.parametrize("path", ["/api/v1/auth/refresh", "/api/v1/auth/logout"])
def test_auth_session_endpoints_reject_missing_or_untrusted_origin(client, path: str) -> None:
    for origin in (None, "https://attacker.example"):
        response = client.post(
            path,
            headers=_cookie_headers(refresh="invalid-refresh", origin=origin),
        )
        assert response.status_code == 403, (path, origin)
        assert response.json()["error"]["code"] == "CSRF_ORIGIN_INVALID"


def test_untrusted_origin_is_rejected_before_cookie_authentication(client, db) -> None:
    admin = make_user(db, role=Role.ADMIN)
    access_token, _ = create_access_token(str(admin.id))

    response = client.patch(
        f"/api/v1/admin/users/{admin.id}",
        headers=_cookie_headers(access=access_token, origin="https://attacker.example"),
        json={"is_active": False},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_ORIGIN_INVALID"


def test_allowed_origin_passes_csrf_guard_on_cookie_mutation(client, db) -> None:
    admin = make_user(db, role=Role.ADMIN)
    access_token, _ = create_access_token(str(admin.id))

    response = client.patch(
        f"/api/v1/admin/users/{admin.id}",
        headers=_cookie_headers(access=access_token),
        json={"is_active": False},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CANNOT_DEACTIVATE_SELF"


def test_a_supplied_role_is_ignored(client) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "climber@example.com", "full_name": "Climber", "password": "Password123!", "role": "ADMIN"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "CUSTOMER"


def test_duplicate_email_conflicts(client) -> None:
    payload = {"email": "dupe@example.com", "full_name": "Dupe", "password": "Password123!"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    again = client.post("/api/v1/auth/register", json={**payload, "email": "DUPE@example.com"})
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "EMAIL_EXISTS"


def test_missing_token_returns_the_envelope(client) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert "www-authenticate" not in response.headers
    assert response.json()["error"]["code"] == "TOKEN_MISSING"
    assert response.json()["error"]["request_id"]


def test_wrong_password_and_unknown_email_look_the_same(client, db) -> None:
    make_user(db, email="known@example.com")
    wrong = client.post(
        "/api/v1/auth/login",
        data={"username": "known@example.com", "password": "nope-nope"},
        headers={"Origin": TRUSTED_ORIGIN},
    )
    unknown = client.post(
        "/api/v1/auth/login",
        data={"username": "ghost@example.com", "password": "nope-nope"},
        headers={"Origin": TRUSTED_ORIGIN},
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["code"] == unknown.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_inactive_user_is_forbidden_not_unauthorized(client, db) -> None:
    make_user(db, email="off@example.com", is_active=False)
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "off@example.com", "password": "Password123!"},
        headers={"Origin": TRUSTED_ORIGIN},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "INACTIVE_USER"


def test_expired_token_has_its_own_code(client) -> None:
    settings = get_settings()
    now = dt.datetime.now(dt.timezone.utc)
    token = jwt.encode(
        {
            "sub": "11111111-1111-1111-1111-111111111111",
            "type": "access",
            "iat": int((now - dt.timedelta(hours=2)).timestamp()),
            "exp": int((now - dt.timedelta(hours=1)).timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    response = client.get("/api/v1/auth/me", headers=_cookie_headers(access=token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_password_shorter_than_eight_is_rejected(client) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "full_name": "Short", "password": "short"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# --- Refresh tokens -----------------------------------------------------------


def test_refresh_rotates_the_token(client, db) -> None:
    user = make_user(db, email="rotate@example.com")
    first = login_headers(client, user.email, "Password123!")
    first_refresh = _cookie_value(first, REFRESH_COOKIE_NAME)

    refreshed = client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=first_refresh))
    assert refreshed.status_code == 204, refreshed.text
    second_refresh = refreshed.cookies.get(REFRESH_COOKIE_NAME)
    assert second_refresh and second_refresh != first_refresh

    # The replacement access cookie works and the new refresh cookie is usable.
    me = client.get("/api/v1/auth/me", headers={"Cookie": refreshed.headers["set-cookie"].split(";")[0]})
    assert me.status_code == 200
    rotated_again = client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=second_refresh))
    assert rotated_again.status_code == 204


def test_replaying_a_rotated_token_revokes_the_whole_family(client, db) -> None:
    user = make_user(db, email="replay@example.com")
    first = login_headers(client, user.email, "Password123!")
    first_refresh = _cookie_value(first, REFRESH_COOKIE_NAME)
    second_response = client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=first_refresh))
    second_refresh = second_response.cookies.get(REFRESH_COOKIE_NAME)
    assert second_response.status_code == 204
    assert second_refresh

    replay = client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=first_refresh))
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "TOKEN_INVALID"
    _assert_cookies_expired(replay)

    # Reuse detection revoked every active token for the user, including `second`.
    compromised = client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=second_refresh))
    assert compromised.status_code == 401
    assert compromised.json()["error"]["code"] == "TOKEN_INVALID"


def test_unknown_refresh_token_is_rejected_and_cleared(client) -> None:
    response = client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh="x" * 64))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "TOKEN_INVALID"
    _assert_cookies_expired(response)


def test_logout_is_idempotent_and_revokes_only_that_token(client, db) -> None:
    user = make_user(db, email="logout@example.com")
    first = login_headers(client, user.email, "Password123!")
    other = login_headers(client, user.email, "Password123!")
    first_refresh = _cookie_value(first, REFRESH_COOKIE_NAME)
    other_refresh = _cookie_value(other, REFRESH_COOKIE_NAME)

    logged_out = client.post("/api/v1/auth/logout", headers=first)
    assert logged_out.status_code == 204
    _assert_cookies_expired(logged_out)
    assert client.post("/api/v1/auth/logout", headers=first).status_code == 204

    assert client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=first_refresh)).status_code == 401
    # A second login session is untouched.
    assert client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=other_refresh)).status_code == 204


def test_logout_all_revokes_every_session_and_expires_cookies(client, db) -> None:
    user = make_user(db, email="logout-all@example.com")
    first = login_headers(client, user.email, "Password123!")
    second = login_headers(client, user.email, "Password123!")
    first_refresh = _cookie_value(first, REFRESH_COOKIE_NAME)
    second_refresh = _cookie_value(second, REFRESH_COOKIE_NAME)

    response = client.post("/api/v1/auth/logout-all", headers=first)
    assert response.status_code == 204
    _assert_cookies_expired(response)

    for refresh_token in (first_refresh, second_refresh):
        assert client.post("/api/v1/auth/refresh", headers=_cookie_headers(refresh=refresh_token)).status_code == 401


def test_deactivated_user_cannot_refresh(client, db) -> None:
    admin = make_user(db, role=Role.ADMIN)
    customer = make_user(db, role=Role.CUSTOMER)
    customer_headers = login_headers(client, customer.email, "Password123!")
    admin_headers = login_headers(client, admin.email, "Password123!")

    client.patch(
        f"/api/v1/admin/users/{customer.id}",
        headers=admin_headers,
        json={"is_active": False},
    )
    response = client.post(
        "/api/v1/auth/refresh",
        headers=_cookie_headers(refresh=_cookie_value(customer_headers, REFRESH_COOKIE_NAME)),
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "INACTIVE_USER"
    _assert_cookies_expired(response)

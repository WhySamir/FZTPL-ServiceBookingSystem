from __future__ import annotations

import datetime as dt

import jwt

from app.core.config import get_settings
from tests.conftest import login_tokens, make_user


def test_register_login_and_me(client) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "New.User@Example.com", "full_name": "New User", "password": "Password123!"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new.user@example.com"  # stored lowercase
    assert body["role"] == "CUSTOMER"

    login = client.post("/api/v1/auth/login", data={"username": "New.User@Example.com", "password": "Password123!"})
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "CUSTOMER"
    assert me.json()["id"] == body["id"]


def test_login_returns_an_access_and_a_refresh_token(client, db) -> None:
    user = make_user(db, email="pair@example.com")
    body = login_tokens(client, user.email, "Password123!")
    assert body["token_type"] == "bearer"
    assert body["access_token"] and body["refresh_token"]
    assert body["access_token"] != body["refresh_token"]
    assert body["expires_in"] == get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60
    assert body["refresh_expires_in"] == get_settings().REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60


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
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "TOKEN_MISSING"
    assert response.json()["error"]["request_id"]


def test_wrong_password_and_unknown_email_look_the_same(client, db) -> None:
    make_user(db, email="known@example.com")
    wrong = client.post("/api/v1/auth/login", data={"username": "known@example.com", "password": "nope-nope"})
    unknown = client.post("/api/v1/auth/login", data={"username": "ghost@example.com", "password": "nope-nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"]["code"] == unknown.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_inactive_user_is_forbidden_not_unauthorized(client, db) -> None:
    make_user(db, email="off@example.com", is_active=False)
    response = client.post("/api/v1/auth/login", data={"username": "off@example.com", "password": "Password123!"})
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
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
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
    first = login_tokens(client, user.email, "Password123!")

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert refreshed.status_code == 200, refreshed.text
    second = refreshed.json()
    assert second["refresh_token"] != first["refresh_token"]

    # The new access token works and the new refresh token is usable.
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {second['access_token']}"})
    assert me.status_code == 200
    rotated_again = client.post("/api/v1/auth/refresh", json={"refresh_token": second["refresh_token"]})
    assert rotated_again.status_code == 200


def test_replaying_a_rotated_token_revokes_the_whole_family(client, db) -> None:
    user = make_user(db, email="replay@example.com")
    first = login_tokens(client, user.email, "Password123!")
    second = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]}).json()

    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "TOKEN_INVALID"

    # Reuse detection revoked every active token for the user, including `second`.
    compromised = client.post("/api/v1/auth/refresh", json={"refresh_token": second["refresh_token"]})
    assert compromised.status_code == 401
    assert compromised.json()["error"]["code"] == "TOKEN_INVALID"


def test_unknown_refresh_token_is_rejected(client) -> None:
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": "x" * 64})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "TOKEN_INVALID"


def test_logout_is_idempotent_and_revokes_only_that_token(client, db) -> None:
    user = make_user(db, email="logout@example.com")
    first = login_tokens(client, user.email, "Password123!")
    other = login_tokens(client, user.email, "Password123!")

    assert client.post("/api/v1/auth/logout", json={"refresh_token": first["refresh_token"]}).status_code == 204
    assert client.post("/api/v1/auth/logout", json={"refresh_token": first["refresh_token"]}).status_code == 204

    assert client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]}).status_code == 401
    # A second login session is untouched.
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": other["refresh_token"]}).status_code == 200


def test_logout_all_revokes_every_session(client, db) -> None:
    user = make_user(db, email="logout-all@example.com")
    first = login_tokens(client, user.email, "Password123!")
    second = login_tokens(client, user.email, "Password123!")

    headers = {"Authorization": f"Bearer {first['access_token']}"}
    assert client.post("/api/v1/auth/logout-all", headers=headers).status_code == 204

    for body in (first, second):
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": body["refresh_token"]}).status_code == 401


def test_deactivated_user_cannot_refresh(client, db) -> None:
    from app.models.enums import Role

    admin = make_user(db, role=Role.ADMIN)
    customer = make_user(db, role=Role.CUSTOMER)
    tokens = login_tokens(client, customer.email, "Password123!")
    admin_headers = {"Authorization": f"Bearer {login_tokens(client, admin.email, 'Password123!')['access_token']}"}

    client.patch(f"/api/v1/admin/users/{customer.id}", headers=admin_headers, json={"is_active": False})
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "INACTIVE_USER"

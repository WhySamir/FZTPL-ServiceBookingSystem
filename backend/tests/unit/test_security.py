from __future__ import annotations

import datetime as dt

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    ALGORITHM,
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_password_hash_and_verify() -> None:
    hashed = hash_password("Password123!")
    assert hashed != "Password123!"
    assert verify_password("Password123!", hashed)
    assert not verify_password("wrong-password", hashed)


def test_verify_rejects_malformed_hash() -> None:
    assert not verify_password("anything", "not-a-bcrypt-hash")


def test_token_round_trip() -> None:
    token, expires_in = create_access_token("11111111-1111-1111-1111-111111111111")
    payload = decode_access_token(token)
    assert payload["sub"] == "11111111-1111-1111-1111-111111111111"
    assert payload["type"] == "access"
    assert "role" not in payload  # roles are read from the database, never the token
    assert expires_in == get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_expired_token_is_reported_as_expired() -> None:
    settings = get_settings()
    past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=5)
    token = jwt.encode(
        {"sub": "abc", "type": "access", "iat": int(past.timestamp()), "exp": int(past.timestamp()) + 1},
        settings.JWT_SECRET_KEY,
        algorithm=ALGORITHM,
    )
    with pytest.raises(TokenError) as excinfo:
        decode_access_token(token)
    assert excinfo.value.code == "TOKEN_EXPIRED"


def test_a_refresh_token_is_not_accepted_as_an_access_token() -> None:
    settings = get_settings()
    now = dt.datetime.now(dt.timezone.utc)
    token = jwt.encode(
        {
            "sub": "abc",
            "type": "refresh",
            "iat": int(now.timestamp()),
            "exp": int((now + dt.timedelta(minutes=5)).timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm=ALGORITHM,
    )
    with pytest.raises(TokenError) as excinfo:
        decode_access_token(token)
    assert excinfo.value.code == "TOKEN_INVALID"


def test_refresh_tokens_are_random_and_only_the_digest_is_kept() -> None:
    raw_one, hash_one = create_refresh_token()
    raw_two, hash_two = create_refresh_token()
    assert raw_one != raw_two
    assert hash_one != hash_two
    assert raw_one != hash_one
    assert len(hash_one) == 64  # SHA-256 hex digest
    assert hash_refresh_token(raw_one) == hash_one

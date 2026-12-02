from __future__ import annotations

import datetime as dt
import hashlib
import secrets

import bcrypt
import jwt

from app.core.config import get_settings

ALGORITHM = "HS256"
# Cheap hash used to equalise timing when the email is unknown. Rounds=4 keeps
# module import fast; the point is the extra verify, not its cost.
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt(rounds=4)).decode()


class TokenError(Exception):
    """Raised with a stable error code: TOKEN_EXPIRED or TOKEN_INVALID."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def hash_password(password: str) -> str:
    settings = get_settings()
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)).decode()


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:  # malformed hash in the database
        return False


def dummy_verify() -> None:
    """Burn roughly one bcrypt verify so a missing user and a wrong password look alike."""
    bcrypt.checkpw(b"dummy-password", _DUMMY_HASH.encode())


def create_access_token(subject: str) -> tuple[str, int]:
    """Short-lived stateless JWT. Carries no role: roles are read from the DB."""
    settings = get_settings()
    now = dt.datetime.now(dt.timezone.utc)
    expires_at = now + dt.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": subject,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)
    return token, settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[ALGORITHM],  # pinned: never trust the header's alg
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("TOKEN_EXPIRED") from exc
    except jwt.PyJWTError as exc:
        raise TokenError("TOKEN_INVALID") from exc
    if payload.get("type") != "access":
        raise TokenError("TOKEN_INVALID")
    return payload


def hash_refresh_token(raw_token: str) -> str:
    """Refresh tokens are opaque; only their SHA-256 digest is stored.

    A database leak therefore does not hand out usable sessions.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_refresh_token() -> tuple[str, str]:
    """Return (raw token for the client, hash for the database)."""
    raw_token = secrets.token_urlsafe(48)
    return raw_token, hash_refresh_token(raw_token)

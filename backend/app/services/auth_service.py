from __future__ import annotations

import datetime as dt
import logging

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    dummy_verify,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.enums import Role
from app.models.mixins import utcnow
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.refresh_token_repository import refresh_token_repository
from app.repositories.user_repository import user_repository
from app.schemas.token import TokenPair
from app.schemas.user import UserRegister

logger = logging.getLogger(__name__)


def register(db: Session, payload: UserRegister) -> User:
    email = payload.email.lower()
    if user_repository.get_by_email(db, email) is not None:
        raise ConflictError("That email is already registered.", code="EMAIL_EXISTS")
    # Role is never taken from the request: self-service registration is always a customer.
    user = User(
        email=email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=Role.CUSTOMER,
    )
    db.add(user)
    db.flush()  # surfaces uq_users_email inside the use-case -> 409
    db.commit()
    logger.info("registered user %s", user.id)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = user_repository.get_by_email(db, email)
    if user is None:
        dummy_verify()  # keep timing close to the wrong-password path
        raise UnauthorizedError("Invalid email or password.", code="INVALID_CREDENTIALS")
    if not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password.", code="INVALID_CREDENTIALS")
    if not user.is_active:
        # Credentials were valid, so this is 403 rather than 401.
        raise ForbiddenError("This account has been deactivated.", code="INACTIVE_USER")
    return user


def _new_pair(db: Session, user: User) -> tuple[TokenPair, RefreshToken]:
    """Build and persist one access/refresh pair. Caller owns the commit."""
    settings = get_settings()
    access_token, expires_in = create_access_token(str(user.id))
    raw_refresh, refresh_hash = create_refresh_token()
    row = RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        expires_at=utcnow() + dt.timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(row)
    db.flush()  # assigns row.id, which the rotated-from token will point at
    pair = TokenPair(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=expires_in,
        refresh_expires_in=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
    )
    return pair, row


def issue_tokens(db: Session, user: User) -> TokenPair:
    pair, _ = _new_pair(db, user)
    db.commit()
    return pair


def rotate_refresh_token(db: Session, raw_token: str) -> TokenPair:
    """Exchange a refresh token for a fresh pair, invalidating the old one.

    Presenting an already-revoked token means it leaked: every active token for
    that user is revoked, forcing a new login (reuse detection).
    """
    row = refresh_token_repository.get_by_hash(db, hash_refresh_token(raw_token), for_update=True)
    if row is None:
        raise UnauthorizedError("Invalid refresh token.", code="TOKEN_INVALID")

    now = utcnow()
    if row.revoked_at is not None:
        if row.replaced_by_id is not None:
            # Already rotated once, so this presentation is a replay: kill the family.
            revoked = refresh_token_repository.revoke_all_for_user(db, row.user_id, when=now)
            db.commit()
            logger.warning("refresh token reuse detected for user %s; revoked %s sessions", row.user_id, revoked)
        raise UnauthorizedError("This refresh token is no longer valid.", code="TOKEN_INVALID")
    if row.expires_at <= now:
        raise UnauthorizedError("Your session has expired. Please sign in again.", code="TOKEN_EXPIRED")

    user = db.get(User, row.user_id)
    if user is None:
        raise UnauthorizedError("Invalid refresh token.", code="TOKEN_INVALID")
    if not user.is_active:
        refresh_token_repository.revoke(row, when=now)
        db.commit()
        raise ForbiddenError("This account has been deactivated.", code="INACTIVE_USER")

    pair, new_row = _new_pair(db, user)
    refresh_token_repository.revoke(row, when=now, replaced_by_id=new_row.id)
    db.commit()
    return pair


def logout(db: Session, raw_token: str) -> None:
    """Idempotent: an unknown or already-revoked token is still a 204."""
    row = refresh_token_repository.get_by_hash(db, hash_refresh_token(raw_token))
    if row is not None and row.revoked_at is None:
        refresh_token_repository.revoke(row)
        db.commit()


def logout_all(db: Session, user: User) -> int:
    revoked = refresh_token_repository.revoke_all_for_user(db, user.id)
    db.commit()
    return revoked

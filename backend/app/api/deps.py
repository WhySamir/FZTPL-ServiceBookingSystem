from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.auth_cookies import ACCESS_COOKIE_NAME
from app.core.security import TokenError, decode_access_token
from app.db.session import get_db
from app.models.enums import Role
from app.models.user import User

# auto_error=False so a missing cookie produces our envelope (TOKEN_MISSING), not FastAPI's generic 401.
access_cookie_scheme = APIKeyCookie(name=ACCESS_COOKIE_NAME, auto_error=False)


def get_current_user(
    credentials: Annotated[str | None, Depends(access_cookie_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if not credentials:
        raise UnauthorizedError("Authentication required.", code="TOKEN_MISSING")
    try:
        payload = decode_access_token(credentials)
    except TokenError as exc:
        message = (
            "Your session has expired. Please sign in again."
            if exc.code == "TOKEN_EXPIRED"
            else "Invalid authentication token."
        )
        raise UnauthorizedError(message, code=exc.code) from exc
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise UnauthorizedError("Invalid authentication token.", code="TOKEN_INVALID") from exc

    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("Invalid authentication token.", code="TOKEN_INVALID")
    if not user.is_active:
        raise ForbiddenError("This account has been deactivated.", code="INACTIVE_USER")
    return user


def _role_guard(*roles: Role):
    def guard(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in {role.value for role in roles}:
            raise ForbiddenError("You do not have access to this resource.", code="FORBIDDEN")
        return user

    return guard


require_customer = _role_guard(Role.CUSTOMER)
require_admin = _role_guard(Role.ADMIN)

CurrentCustomer = Annotated[User, Depends(require_customer)]
CurrentAdmin = Annotated[User, Depends(require_admin)]
CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]

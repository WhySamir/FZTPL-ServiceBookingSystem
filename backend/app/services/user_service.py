from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.core.pagination import Pagination
from app.models.enums import Role
from app.models.user import User
from app.repositories.user_repository import user_repository
from app.schemas.user import UserRead


def list_users(
    db: Session,
    *,
    role: Role | None,
    is_active: bool | None,
    search: str | None,
    sort_by: str,
    sort_order: str,
    pg: Pagination,
) -> tuple[list[UserRead], int]:
    items, total = user_repository.list_users(
        db,
        role=role,
        is_active=is_active,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=pg.offset,
        limit=pg.limit,
    )
    return [UserRead.model_validate(item) for item in items], total


def set_active(db: Session, actor: User, user_id: uuid.UUID, is_active: bool) -> UserRead:
    user = user_repository.get(db, user_id)
    if user is None:
        raise NotFoundError("User not found.", code="USER_NOT_FOUND")
    if user.id == actor.id and not is_active:
        raise ConflictError("You cannot deactivate your own account.", code="CANNOT_DEACTIVATE_SELF")
    if user.is_active != is_active:
        user.is_active = is_active
        db.flush()
        db.commit()
    return UserRead.model_validate(user)

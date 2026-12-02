from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import Role
from app.models.user import User
from app.repositories.base import apply_sort, escape_like

SORTABLE = {"created_at": User.created_at, "email": User.email}


class UserRepository:
    def get(self, db: Session, user_id: uuid.UUID) -> User | None:
        return db.get(User, user_id)

    def get_by_email(self, db: Session, email: str) -> User | None:
        return db.scalar(select(User).where(User.email == email.lower()))

    def list_users(
        self,
        db: Session,
        *,
        role: Role | None,
        is_active: bool | None,
        search: str | None,
        sort_by: str,
        sort_order: str,
        offset: int,
        limit: int,
    ) -> tuple[list[User], int]:
        stmt = select(User)
        if role is not None:
            stmt = stmt.where(User.role == role.value)
        if is_active is not None:
            stmt = stmt.where(User.is_active.is_(is_active))
        if search:
            pattern = f"%{escape_like(search)}%"
            stmt = stmt.where(
                User.email.ilike(pattern, escape="\\") | User.full_name.ilike(pattern, escape="\\")
            )
        total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = apply_sort(stmt, SORTABLE, sort_by, sort_order, "created_at", User.id)
        items = list(db.scalars(stmt.offset(offset).limit(limit)).all())
        return items, total


user_repository = UserRepository()

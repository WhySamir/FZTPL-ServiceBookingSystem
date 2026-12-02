from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.mixins import utcnow
from app.models.refresh_token import RefreshToken


class RefreshTokenRepository:
    def get_by_hash(self, db: Session, token_hash: str, *, for_update: bool = False) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        if for_update:
            # Two concurrent refreshes of the same token must not both succeed.
            stmt = stmt.with_for_update()
        return db.scalar(stmt)

    def revoke(
        self,
        token: RefreshToken,
        *,
        when: dt.datetime | None = None,
        replaced_by_id: uuid.UUID | None = None,
    ) -> None:
        if token.revoked_at is None:
            token.revoked_at = when or utcnow()
        if replaced_by_id is not None:
            token.replaced_by_id = replaced_by_id

    def revoke_all_for_user(self, db: Session, user_id: uuid.UUID, *, when: dt.datetime | None = None) -> int:
        result = db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=when or utcnow())
        )
        return result.rowcount or 0


refresh_token_repository = RefreshTokenRepository()

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.service import Service
from app.repositories.base import apply_sort, escape_like

SORTABLE = {"name": Service.name, "price": Service.price, "created_at": Service.created_at}


class ServiceRepository:
    def get(self, db: Session, service_id: uuid.UUID) -> Service | None:
        return db.get(Service, service_id)

    def get_share_locked(self, db: Session, service_id: uuid.UUID) -> Service | None:
        """FOR SHARE: concurrent booking creation proceeds, deactivation waits."""
        return db.scalar(select(Service).where(Service.id == service_id).with_for_update(read=True))

    def get_by_name(self, db: Session, name: str) -> Service | None:
        return db.scalar(select(Service).where(Service.name == name))

    def list_services(
        self,
        db: Session,
        *,
        is_available: bool | None,
        search: str | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        sort_by: str,
        sort_order: str,
        offset: int,
        limit: int,
    ) -> tuple[list[Service], int]:
        stmt = select(Service)
        if is_available is not None:
            stmt = stmt.where(Service.is_available.is_(is_available))
        if search:
            stmt = stmt.where(Service.name.ilike(f"%{escape_like(search)}%", escape="\\"))
        if min_price is not None:
            stmt = stmt.where(Service.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Service.price <= max_price)
        total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = apply_sort(stmt, SORTABLE, sort_by, sort_order, "name", Service.id)
        items = list(db.scalars(stmt.offset(offset).limit(limit)).all())
        return items, total


service_repository = ServiceRepository()

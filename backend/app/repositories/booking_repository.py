from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.booking import Booking
from app.models.enums import BookingStatus
from app.repositories.base import apply_sort

SORTABLE = {
    "scheduled_at": Booking.scheduled_at,
    "created_at": Booking.created_at,
    "status": Booking.status,
}

EAGER = (selectinload(Booking.service), selectinload(Booking.customer))


def _date_bounds(date_from: dt.date | None, date_to: dt.date | None) -> list:
    clauses = []
    if date_from is not None:
        clauses.append(Booking.scheduled_at >= dt.datetime.combine(date_from, dt.time.min, tzinfo=dt.timezone.utc))
    if date_to is not None:
        # Half-open: the whole UTC day of date_to is included.
        clauses.append(
            Booking.scheduled_at
            < dt.datetime.combine(date_to + dt.timedelta(days=1), dt.time.min, tzinfo=dt.timezone.utc)
        )
    return clauses


class BookingRepository:
    def get_with_relations(self, db: Session, booking_id: uuid.UUID) -> Booking | None:
        return db.scalar(select(Booking).where(Booking.id == booking_id).options(*EAGER))

    def get_locked(self, db: Session, booking_id: uuid.UUID, *, user_id: uuid.UUID | None = None) -> Booking | None:
        stmt = select(Booking).where(Booking.id == booking_id).options(*EAGER).with_for_update()
        if user_id is not None:
            stmt = stmt.where(Booking.user_id == user_id)
        return db.scalar(stmt)

    def list_bookings(
        self,
        db: Session,
        *,
        user_id: uuid.UUID | None,
        status: BookingStatus | None,
        date_from: dt.date | None,
        date_to: dt.date | None,
        sort_by: str,
        sort_order: str,
        offset: int,
        limit: int,
    ) -> tuple[list[Booking], int]:
        stmt = select(Booking).options(*EAGER)
        if user_id is not None:
            stmt = stmt.where(Booking.user_id == user_id)
        if status is not None:
            stmt = stmt.where(Booking.status == status.value)
        for clause in _date_bounds(date_from, date_to):
            stmt = stmt.where(clause)
        total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = apply_sort(stmt, SORTABLE, sort_by, sort_order, "scheduled_at", Booking.id)
        items = list(db.scalars(stmt.offset(offset).limit(limit)).all())
        return items, total

    def counts_by_status(self, db: Session, *, user_id: uuid.UUID | None = None) -> dict[str, int]:
        stmt = select(Booking.status, func.count()).group_by(Booking.status)
        if user_id is not None:
            stmt = stmt.where(Booking.user_id == user_id)
        counts = {status.value: 0 for status in BookingStatus}
        for status, count in db.execute(stmt).all():
            counts[str(status)] = count
        return counts

    def next_upcoming(self, db: Session, user_id: uuid.UUID) -> Booking | None:
        now = dt.datetime.now(dt.timezone.utc)
        return db.scalar(
            select(Booking)
            .where(
                Booking.user_id == user_id,
                Booking.scheduled_at >= now,
                Booking.status.in_([BookingStatus.PENDING.value, BookingStatus.CONFIRMED.value]),
            )
            .options(*EAGER)
            .order_by(Booking.scheduled_at.asc())
            .limit(1)
        )

    def sum_by_status(self, db: Session, status: BookingStatus) -> Decimal:
        total = db.scalar(
            select(func.coalesce(func.sum(Booking.price_at_booking), 0)).where(Booking.status == status.value)
        )
        return Decimal(total or 0)

    def recent(self, db: Session, limit: int = 5) -> list[Booking]:
        return list(
            db.scalars(
                select(Booking).options(*EAGER).order_by(Booking.created_at.desc(), Booking.id.asc()).limit(limit)
            ).all()
        )


booking_repository = BookingRepository()

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.enums import BookingStatus, Role
from app.repositories.booking_repository import booking_repository
from app.schemas.stats import AdminStats
from app.services.booking_service import to_read


def admin_stats(db: Session) -> AdminStats:
    return AdminStats(
        status_counts=booking_repository.counts_by_status(db),
        # Revenue counts completed work only; cancelled bookings are excluded.
        revenue=booking_repository.sum_by_status(db, BookingStatus.COMPLETED),
        pipeline_pending=booking_repository.sum_by_status(db, BookingStatus.PENDING),
        pipeline_confirmed=booking_repository.sum_by_status(db, BookingStatus.CONFIRMED),
        pipeline_in_progress=booking_repository.sum_by_status(db, BookingStatus.IN_PROGRESS),
        recent_bookings=[to_read(booking, role=Role.ADMIN) for booking in booking_repository.recent(db)],
    )

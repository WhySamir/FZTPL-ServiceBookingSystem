from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel

from app.schemas.booking import BookingRead


class AdminStats(BaseModel):
    status_counts: dict[str, int]
    revenue: Decimal
    pipeline_pending: Decimal
    pipeline_confirmed: Decimal
    pipeline_in_progress: Decimal
    recent_bookings: list[BookingRead]

from __future__ import annotations

import datetime as dt
import re
import uuid
from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import BookingStatus
from app.schemas.service import ServiceSummary


class BookingCreate(BaseModel):
    service_id: uuid.UUID
    scheduled_at: AwareDatetime
    contact_phone: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("scheduled_at")
    @classmethod
    def validate_slot(cls, value: dt.datetime) -> dt.datetime:
        value = value.astimezone(dt.timezone.utc)
        if value.second or value.microsecond:
            raise ValueError("scheduled_at must be on an exact 15-minute boundary")
        if value.minute % 15:
            raise ValueError("scheduled_at must be on an exact 15-minute boundary (00, 15, 30 or 45 minutes)")
        if value <= dt.datetime.now(dt.timezone.utc):
            raise ValueError("scheduled_at must be in the future")
        return value

    @field_validator("contact_phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not re.fullmatch(r"\+?[0-9(][0-9 ()\-]{5,30}", value):
            raise ValueError("contact_phone must be a phone number (digits, spaces, +, -, parentheses)")
        return value

    @field_validator("notes")
    @classmethod
    def strip_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class CustomerSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: EmailStr


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    service_id: uuid.UUID
    status: BookingStatus
    scheduled_at: dt.datetime
    contact_phone: str | None = None
    notes: str | None = None
    price_at_booking: Decimal
    cancelled_at: dt.datetime | None = None
    created_at: dt.datetime
    updated_at: dt.datetime
    payment_proof_uploaded_at: dt.datetime | None = None
    has_payment_proof: bool = False

    service: ServiceSummary
    customer: CustomerSummary

    # Server-computed action hints; each is populated for exactly one audience.
    can_cancel: bool | None = None
    allowed_next_statuses: list[BookingStatus] | None = None


class PaymentProofRead(BaseModel):
    """A stored screenshot, base64-encoded so the browser can show it directly."""

    booking_id: uuid.UUID
    filename: str
    content_type: str
    uploaded_at: dt.datetime
    data_url: str


class BookingStatusUpdate(BaseModel):
    status: BookingStatus


class BookingSummary(BaseModel):
    counts: dict[str, int]
    next_upcoming: BookingRead | None = None

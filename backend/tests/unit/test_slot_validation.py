from __future__ import annotations

import datetime as dt
import uuid

import pytest
from pydantic import ValidationError

from app.schemas.booking import BookingCreate


def _payload(when: dt.datetime) -> BookingCreate:
    return BookingCreate(service_id=uuid.uuid4(), scheduled_at=when)


def test_accepts_a_future_quarter_hour_slot() -> None:
    slot = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).replace(minute=15, second=0, microsecond=0)
    assert _payload(slot).scheduled_at == slot


@pytest.mark.parametrize("minute", [1, 7, 14, 29, 59])
def test_rejects_unaligned_minutes(minute: int) -> None:
    slot = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).replace(minute=minute, second=0, microsecond=0)
    with pytest.raises(ValidationError):
        _payload(slot)


def test_rejects_seconds() -> None:
    slot = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).replace(minute=0, second=30, microsecond=0)
    with pytest.raises(ValidationError):
        _payload(slot)


def test_rejects_the_past() -> None:
    slot = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    with pytest.raises(ValidationError):
        _payload(slot)


def test_naive_datetimes_are_rejected() -> None:
    slot = (dt.datetime.now() + dt.timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    with pytest.raises(ValidationError):
        _payload(slot)


def test_a_non_utc_offset_is_normalised_to_utc() -> None:
    tz = dt.timezone(dt.timedelta(hours=3))
    local_slot = (dt.datetime.now(tz) + dt.timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    parsed = _payload(local_slot).scheduled_at
    assert parsed.tzinfo == dt.timezone.utc
    assert parsed == local_slot.astimezone(dt.timezone.utc)


@pytest.mark.parametrize("phone", ["123456", "+91 98765-43210", "(555) 123-4567"])
def test_accepts_plausible_phone_numbers(phone: str) -> None:
    slot = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    payload = BookingCreate(service_id=uuid.uuid4(), scheduled_at=slot, contact_phone=phone)
    assert payload.contact_phone == phone


@pytest.mark.parametrize("phone", ["call me", "abc123", "+"])
def test_rejects_implausible_phone_numbers(phone: str) -> None:
    slot = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    with pytest.raises(ValidationError):
        BookingCreate(service_id=uuid.uuid4(), scheduled_at=slot, contact_phone=phone)

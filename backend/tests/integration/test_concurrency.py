"""Locks are exercised on separate connections: the savepoint fixture cannot do this.

Rows created here are committed for real, so a fixture truncates the tables after
each test.
"""

from __future__ import annotations

import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models import Role, Service, User
from app.models.enums import BookingStatus
from app.schemas.booking import BookingCreate
from app.services import booking_service
from tests.conftest import make_booking, make_service, make_user


@pytest.fixture
def sessions(engine):
    def factory() -> Session:
        return Session(bind=engine, expire_on_commit=False)

    yield factory
    with engine.connect() as conn:
        conn.execute(text("TRUNCATE bookings, refresh_tokens, services, users CASCADE"))
        conn.commit()


def _future_slot(minutes: int = 0) -> dt.datetime:
    base = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=2)
    return base.replace(hour=11, minute=minutes, second=0, microsecond=0)


def test_two_customers_racing_for_one_slot_produce_one_booking(sessions) -> None:
    setup = sessions()
    first = make_user(setup, role=Role.CUSTOMER)
    second = make_user(setup, role=Role.CUSTOMER)
    service = make_service(setup)
    slot = _future_slot()
    setup.close()

    barrier = Barrier(2)

    def attempt(user_id):
        session = sessions()
        try:
            barrier.wait(timeout=10)
            booking_service.create_booking(
                session,
                session.get(User, user_id),
                BookingCreate(service_id=service.id, scheduled_at=slot),
            )
            return "created"
        except (ConflictError, IntegrityError):
            return "slot_taken"
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [first.id, second.id]))

    assert sorted(results) == ["created", "slot_taken"]

    verify = sessions()
    try:
        assert verify.scalar(text("SELECT count(*) FROM bookings WHERE service_id = :sid"), {"sid": service.id}) == 1
    finally:
        verify.close()


def test_two_admins_racing_on_the_same_transition_produce_one_change(sessions) -> None:
    setup = sessions()
    customer = make_user(setup, role=Role.CUSTOMER)
    service = make_service(setup)
    booking = make_booking(setup, user=customer, service=service, scheduled_at=_future_slot(15))
    booking_id = booking.id
    setup.close()

    barrier = Barrier(2)

    def confirm():
        session = sessions()
        try:
            barrier.wait(timeout=10)
            booking_service.change_status(session, booking_id, BookingStatus.CONFIRMED)
            return "confirmed"
        except ConflictError as exc:
            return exc.code
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: confirm(), range(2)))

    assert sorted(results) == ["INVALID_STATUS_TRANSITION", "confirmed"]

    verify = sessions()
    try:
        status = verify.scalar(text("SELECT status FROM bookings WHERE id = :id"), {"id": booking_id})
        assert status == "CONFIRMED"
    finally:
        verify.close()


def test_a_booking_cannot_slip_in_while_the_service_is_being_deactivated(sessions) -> None:
    setup = sessions()
    customer = make_user(setup, role=Role.CUSTOMER)
    service = make_service(setup)
    slot = _future_slot(30)
    setup.close()

    deactivator = sessions()
    locked = deactivator.get(Service, service.id)
    locked.is_available = False
    deactivator.flush()  # holds the row lock, not committed yet

    outcome: dict[str, str] = {}

    def attempt() -> None:
        session = sessions()
        try:
            booking_service.create_booking(
                session, session.get(User, customer.id), BookingCreate(service_id=service.id, scheduled_at=slot)
            )
            outcome["result"] = "created"
        except ConflictError as exc:
            outcome["result"] = exc.code
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(attempt)
        time.sleep(0.5)  # let the booking reach the FOR SHARE lock
        deactivator.commit()
        deactivator.close()
        future.result(timeout=15)

    assert outcome["result"] == "SERVICE_UNAVAILABLE"

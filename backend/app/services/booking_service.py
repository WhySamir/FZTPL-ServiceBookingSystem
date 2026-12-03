from __future__ import annotations

import base64
import datetime as dt
import logging
import uuid

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.core.payment_proofs import delete_payment_proof, load_payment_proof, save_payment_proof
from app.core.pagination import Pagination
from app.models.booking import Booking
from app.models.enums import (
    ALLOWED_TRANSITIONS,
    BookingStatus,
    Role,
    admin_allowed_targets,
    customer_can_cancel,
)
from app.models.mixins import utcnow
from app.models.user import User
from app.repositories.booking_repository import booking_repository
from app.repositories.service_repository import service_repository
from app.schemas.booking import BookingCreate, BookingRead, BookingSummary, PaymentProofRead

logger = logging.getLogger(__name__)

# A screenshot makes no sense once the job is cancelled or already completed.
PAYMENT_PROOF_STATUSES = frozenset(
    {BookingStatus.PENDING, BookingStatus.CONFIRMED, BookingStatus.IN_PROGRESS}
)


def _status(booking: Booking) -> BookingStatus:
    return BookingStatus(booking.status)


def to_read(booking: Booking, *, role: Role) -> BookingRead:
    """Attach the server-computed action hints for exactly one audience."""
    read = BookingRead.model_validate(booking)
    read.has_payment_proof = booking.payment_proof_filename is not None
    if role == Role.ADMIN:
        read.allowed_next_statuses = admin_allowed_targets(_status(booking))
    else:
        read.can_cancel = customer_can_cancel(_status(booking)) and booking.scheduled_at > utcnow()
    return read


def _validate_transition(booking: Booking, target: BookingStatus) -> None:
    if target not in ALLOWED_TRANSITIONS[_status(booking)]:
        raise ConflictError(
            f"A {_status(booking).value} booking cannot be changed to {target.value}.",
            code="INVALID_STATUS_TRANSITION",
        )


def _apply_transition(booking: Booking, target: BookingStatus) -> None:
    previous = _status(booking)
    booking.status = target
    if target is BookingStatus.CANCELLED:
        booking.cancelled_at = utcnow()
    logger.info("booking %s transition %s -> %s", booking.id, previous.value, target.value)


def create_booking(db: Session, user: User, payload: BookingCreate) -> BookingRead:
    # FOR SHARE: other bookings proceed in parallel, a deactivation UPDATE waits.
    service = service_repository.get_share_locked(db, payload.service_id)
    if service is None:
        raise NotFoundError("Service not found.", code="SERVICE_NOT_FOUND")
    if not service.is_available:
        raise ConflictError("This service is not available for booking.", code="SERVICE_UNAVAILABLE")

    booking = Booking(
        user_id=user.id,
        service_id=service.id,
        status=BookingStatus.PENDING,
        scheduled_at=payload.scheduled_at,
        contact_phone=payload.contact_phone,
        notes=payload.notes,
        price_at_booking=service.price,
    )
    booking.service = service
    booking.customer = user
    db.add(booking)
    db.flush()  # the partial unique index raises here -> 409 SLOT_UNAVAILABLE
    db.commit()
    return to_read(booking, role=Role.CUSTOMER)


def list_customer_bookings(
    db: Session,
    user: User,
    *,
    status: BookingStatus | None,
    date_from: dt.date | None,
    date_to: dt.date | None,
    sort_by: str,
    sort_order: str,
    pg: Pagination,
) -> tuple[list[BookingRead], int]:
    items, total = booking_repository.list_bookings(
        db,
        user_id=user.id,  # owner scoping lives in the query, not in a post-filter
        status=status,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=pg.offset,
        limit=pg.limit,
    )
    return [to_read(item, role=Role.CUSTOMER) for item in items], total


def get_customer_booking(db: Session, user: User, booking_id: uuid.UUID) -> BookingRead:
    booking = booking_repository.get_with_relations(db, booking_id)
    if booking is None or booking.user_id != user.id:
        # 404, not 403: another customer's booking must not be confirmed to exist.
        raise NotFoundError("Booking not found.", code="BOOKING_NOT_FOUND")
    return to_read(booking, role=Role.CUSTOMER)


def cancel_booking(db: Session, user: User, booking_id: uuid.UUID) -> BookingRead:
    booking = booking_repository.get_locked(db, booking_id, user_id=user.id)
    if booking is None:
        raise NotFoundError("Booking not found.", code="BOOKING_NOT_FOUND")
    _validate_transition(booking, BookingStatus.CANCELLED)
    if booking.scheduled_at <= utcnow():
        raise ConflictError(
            "The cancellation window for this booking has closed.",
            code="CANCELLATION_WINDOW_CLOSED",
        )
    _apply_transition(booking, BookingStatus.CANCELLED)
    db.flush()
    db.commit()
    return to_read(booking, role=Role.CUSTOMER)


def list_all_bookings(
    db: Session,
    *,
    status: BookingStatus | None,
    date_from: dt.date | None,
    date_to: dt.date | None,
    sort_by: str,
    sort_order: str,
    pg: Pagination,
) -> tuple[list[BookingRead], int]:
    items, total = booking_repository.list_bookings(
        db,
        user_id=None,
        status=status,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=pg.offset,
        limit=pg.limit,
    )
    return [to_read(item, role=Role.ADMIN) for item in items], total


def get_admin_booking(db: Session, booking_id: uuid.UUID) -> BookingRead:
    booking = booking_repository.get_with_relations(db, booking_id)
    if booking is None:
        raise NotFoundError("Booking not found.", code="BOOKING_NOT_FOUND")
    return to_read(booking, role=Role.ADMIN)


def change_status(db: Session, booking_id: uuid.UUID, target: BookingStatus) -> BookingRead:
    booking = booking_repository.get_locked(db, booking_id)
    if booking is None:
        raise NotFoundError("Booking not found.", code="BOOKING_NOT_FOUND")
    _validate_transition(booking, target)
    _apply_transition(booking, target)
    db.flush()
    db.commit()
    return to_read(booking, role=Role.ADMIN)


def upload_payment_proof(
    db: Session, user: User, booking_id: uuid.UUID, *, data: bytes
) -> BookingRead:
    booking = booking_repository.get_locked(db, booking_id, user_id=user.id)
    if booking is None:
        raise NotFoundError("Booking not found.", code="BOOKING_NOT_FOUND")
    if _status(booking) not in PAYMENT_PROOF_STATUSES:
        raise ConflictError(
            "A payment screenshot cannot be added to this booking.",
            code="PAYMENT_PROOF_NOT_ALLOWED",
        )

    filename, content_type = save_payment_proof(data)
    previous = booking.payment_proof_filename
    booking.payment_proof_filename = filename
    booking.payment_proof_content_type = content_type
    booking.payment_proof_uploaded_at = utcnow()
    db.flush()
    db.commit()

    # Re-uploading replaces the old screenshot; done after the commit so a failed
    # transaction never leaves the row pointing at a deleted file.
    if previous and previous != filename:
        delete_payment_proof(previous)

    logger.info("booking %s payment proof uploaded", booking.id)
    return to_read(booking, role=Role.CUSTOMER)


def _payment_proof_read(booking: Booking) -> PaymentProofRead:
    filename = booking.payment_proof_filename
    if not filename or booking.payment_proof_uploaded_at is None:
        raise NotFoundError(
            "This booking has no payment screenshot yet.", code="PAYMENT_PROOF_NOT_FOUND"
        )

    content = load_payment_proof(filename)
    if content is None:
        raise NotFoundError(
            "The payment screenshot is no longer stored on the server.",
            code="PAYMENT_PROOF_MISSING",
        )

    content_type = booking.payment_proof_content_type or "image/png"
    encoded = base64.b64encode(content).decode("ascii")
    return PaymentProofRead(
        booking_id=booking.id,
        filename=filename,
        content_type=content_type,
        uploaded_at=booking.payment_proof_uploaded_at,
        data_url=f"data:{content_type};base64,{encoded}",
    )


def get_customer_payment_proof(
    db: Session, user: User, booking_id: uuid.UUID
) -> PaymentProofRead:
    booking = booking_repository.get_with_relations(db, booking_id)
    if booking is None or booking.user_id != user.id:
        raise NotFoundError("Booking not found.", code="BOOKING_NOT_FOUND")
    return _payment_proof_read(booking)


def get_admin_payment_proof(db: Session, booking_id: uuid.UUID) -> PaymentProofRead:
    booking = booking_repository.get_with_relations(db, booking_id)
    if booking is None:
        raise NotFoundError("Booking not found.", code="BOOKING_NOT_FOUND")
    return _payment_proof_read(booking)


def customer_summary(db: Session, user: User) -> BookingSummary:
    counts = booking_repository.counts_by_status(db, user_id=user.id)
    upcoming = booking_repository.next_upcoming(db, user.id)
    return BookingSummary(
        counts=counts,
        next_upcoming=to_read(upcoming, role=Role.CUSTOMER) if upcoming is not None else None,
    )

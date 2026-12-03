from __future__ import annotations

import datetime as dt
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.api.deps import CurrentCustomer, DbSession
from app.core.pagination import Pagination, pagination, to_page
from app.core.payment_proofs import MAX_PAYMENT_PROOF_BYTES
from app.models.enums import BookingStatus
from app.schemas.booking import BookingCreate, BookingRead, BookingSummary, PaymentProofRead
from app.schemas.common import ErrorResponse, Page
from app.services import booking_service

router = APIRouter(prefix="/bookings", tags=["Bookings"])

SortBy = Literal["scheduled_at", "created_at", "status"]
SortOrder = Literal["asc", "desc"]
PageParams = Annotated[Pagination, Depends(pagination)]

COMMON_ERRORS = {
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    404: {"model": ErrorResponse},
    409: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
}


@router.post(
    "",
    response_model=BookingRead,
    response_model_exclude_none=True,
    status_code=201,
    summary="Create a booking",
    responses=COMMON_ERRORS,
)
def create_booking(payload: BookingCreate, db: DbSession, user: CurrentCustomer) -> BookingRead:
    return booking_service.create_booking(db, user, payload)


# Declared before /{booking_id} so "summary" is not parsed as a UUID.
@router.get(
    "/summary",
    response_model=BookingSummary,
    response_model_exclude_none=True,
    summary="Counts by status and the next upcoming booking",
    responses=COMMON_ERRORS,
)
def booking_summary(db: DbSession, user: CurrentCustomer) -> BookingSummary:
    return booking_service.customer_summary(db, user)


@router.get(
    "",
    response_model=Page[BookingRead],
    response_model_exclude_none=True,
    summary="My bookings",
    responses=COMMON_ERRORS,
)
def list_my_bookings(
    db: DbSession,
    user: CurrentCustomer,
    pg: PageParams,
    status: BookingStatus | None = None,
    date_from: dt.date | None = None,
    date_to: dt.date | None = None,
    sort_by: SortBy = "scheduled_at",
    sort_order: SortOrder = "desc",
) -> Page[BookingRead]:
    items, total = booking_service.list_customer_bookings(
        db,
        user,
        status=status,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        pg=pg,
    )
    return to_page(items, total, pg)


@router.get(
    "/{booking_id}",
    response_model=BookingRead,
    response_model_exclude_none=True,
    summary="Booking details",
    responses=COMMON_ERRORS,
)
def get_my_booking(booking_id: uuid.UUID, db: DbSession, user: CurrentCustomer) -> BookingRead:
    return booking_service.get_customer_booking(db, user, booking_id)


@router.post(
    "/{booking_id}/cancel",
    response_model=BookingRead,
    response_model_exclude_none=True,
    summary="Cancel an eligible booking",
    responses=COMMON_ERRORS,
)
def cancel_booking(booking_id: uuid.UUID, db: DbSession, user: CurrentCustomer) -> BookingRead:
    return booking_service.cancel_booking(db, user, booking_id)


@router.post(
    "/{booking_id}/payment-proof",
    response_model=BookingRead,
    response_model_exclude_none=True,
    summary="Upload the payment screenshot for a booking",
    responses=COMMON_ERRORS,
)
def upload_payment_proof(
    booking_id: uuid.UUID,
    file: Annotated[UploadFile, File(description="PNG, JPG or WebP screenshot, at most 5 MB")],
    db: DbSession,
    user: CurrentCustomer,
) -> BookingRead:
    # Read one byte past the limit so an oversized upload is rejected, not buffered whole.
    data = file.file.read(MAX_PAYMENT_PROOF_BYTES + 1)
    return booking_service.upload_payment_proof(db, user, booking_id, data=data)


@router.get(
    "/{booking_id}/payment-proof",
    response_model=PaymentProofRead,
    summary="Payment screenshot as a base64 data URL",
    responses=COMMON_ERRORS,
)
def get_payment_proof(
    booking_id: uuid.UUID, db: DbSession, user: CurrentCustomer
) -> PaymentProofRead:
    return booking_service.get_customer_payment_proof(db, user, booking_id)

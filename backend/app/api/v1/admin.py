from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import CurrentAdmin, DbSession
from app.core.pagination import Pagination, pagination, to_page
from app.models.enums import BookingStatus, Role
from app.schemas.booking import BookingRead, BookingStatusUpdate, PaymentProofRead
from app.schemas.common import ErrorResponse, Page
from app.schemas.service import ServiceCreate, ServiceRead, ServiceUpdate
from app.schemas.stats import AdminStats
from app.schemas.user import UserRead, UserUpdate
from app.services import booking_service, service_service, stats_service, user_service

router = APIRouter(prefix="/admin", tags=["Admin"])

ServiceSortBy = Literal["name", "price", "created_at"]
BookingSortBy = Literal["scheduled_at", "created_at", "status"]
UserSortBy = Literal["created_at", "email"]
SortOrder = Literal["asc", "desc"]
PageParams = Annotated[Pagination, Depends(pagination)]

ERRORS = {
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    404: {"model": ErrorResponse},
    409: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
}

# --- Services -----------------------------------------------------------------


@router.get("/services", response_model=Page[ServiceRead], summary="All services (incl. inactive)", responses=ERRORS)
def list_services(
    db: DbSession,
    admin: CurrentAdmin,
    pg: PageParams,
    is_available: bool | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    sort_by: ServiceSortBy = "name",
    sort_order: SortOrder = "asc",
) -> Page[ServiceRead]:
    items, total = service_service.list_admin(
        db,
        is_available=is_available,
        search=search,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        sort_order=sort_order,
        pg=pg,
    )
    return to_page(items, total, pg)


@router.get(
    "/services/{service_id}",
    response_model=ServiceRead,
    summary="Service by id (incl. inactive)",
    responses=ERRORS,
)
def get_service(service_id: uuid.UUID, db: DbSession, admin: CurrentAdmin) -> ServiceRead:
    return service_service.get_admin(db, service_id)


@router.post("/services", response_model=ServiceRead, status_code=201, summary="Create a service", responses=ERRORS)
def create_service(payload: ServiceCreate, db: DbSession, admin: CurrentAdmin) -> ServiceRead:
    return service_service.create(db, payload)


@router.patch("/services/{service_id}", response_model=ServiceRead, summary="Update a service", responses=ERRORS)
def update_service(service_id: uuid.UUID, payload: ServiceUpdate, db: DbSession, admin: CurrentAdmin) -> ServiceRead:
    return service_service.update(db, service_id, payload)


@router.delete(
    "/services/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a service (idempotent)",
    responses=ERRORS,
)
def deactivate_service(service_id: uuid.UUID, db: DbSession, admin: CurrentAdmin) -> Response:
    service_service.deactivate(db, service_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Bookings -----------------------------------------------------------------


@router.get(
    "/bookings",
    response_model=Page[BookingRead],
    response_model_exclude_none=True,
    summary="All bookings",
    responses=ERRORS,
)
def list_bookings(
    db: DbSession,
    admin: CurrentAdmin,
    pg: PageParams,
    status_filter: Annotated[BookingStatus | None, Query(alias="status")] = None,
    date_from: dt.date | None = None,
    date_to: dt.date | None = None,
    sort_by: BookingSortBy = "scheduled_at",
    sort_order: SortOrder = "desc",
) -> Page[BookingRead]:
    items, total = booking_service.list_all_bookings(
        db,
        status=status_filter,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        pg=pg,
    )
    return to_page(items, total, pg)


@router.get(
    "/bookings/{booking_id}",
    response_model=BookingRead,
    response_model_exclude_none=True,
    summary="Booking by id",
    responses=ERRORS,
)
def get_booking(booking_id: uuid.UUID, db: DbSession, admin: CurrentAdmin) -> BookingRead:
    return booking_service.get_admin_booking(db, booking_id)


@router.patch(
    "/bookings/{booking_id}/status",
    response_model=BookingRead,
    response_model_exclude_none=True,
    summary="Change booking status",
    responses=ERRORS,
)
def update_booking_status(
    booking_id: uuid.UUID, payload: BookingStatusUpdate, db: DbSession, admin: CurrentAdmin
) -> BookingRead:
    return booking_service.change_status(db, booking_id, payload.status)


@router.get(
    "/bookings/{booking_id}/payment-proof",
    response_model=PaymentProofRead,
    summary="A booking's payment screenshot as a base64 data URL",
    responses=ERRORS,
)
def get_booking_payment_proof(
    booking_id: uuid.UUID, db: DbSession, admin: CurrentAdmin
) -> PaymentProofRead:
    return booking_service.get_admin_payment_proof(db, booking_id)


# --- Users and stats -----------------------------------------------------------


@router.get("/users", response_model=Page[UserRead], summary="List users", responses=ERRORS)
def list_users(
    db: DbSession,
    admin: CurrentAdmin,
    pg: PageParams,
    role: Role | None = None,
    is_active: bool | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
    sort_by: UserSortBy = "created_at",
    sort_order: SortOrder = "desc",
) -> Page[UserRead]:
    items, total = user_service.list_users(
        db, role=role, is_active=is_active, search=search, sort_by=sort_by, sort_order=sort_order, pg=pg
    )
    return to_page(items, total, pg)


@router.patch("/users/{user_id}", response_model=UserRead, summary="Activate or deactivate a user", responses=ERRORS)
def update_user(user_id: uuid.UUID, payload: UserUpdate, db: DbSession, admin: CurrentAdmin) -> UserRead:
    return user_service.set_active(db, admin, user_id, payload.is_active)


@router.get("/stats", response_model=AdminStats, response_model_exclude_none=True, summary="Dashboard stats", responses=ERRORS)
def stats(db: DbSession, admin: CurrentAdmin) -> AdminStats:
    return stats_service.admin_stats(db)

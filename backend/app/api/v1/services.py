from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession
from app.core.pagination import Pagination, pagination, to_page
from app.schemas.common import ErrorResponse, Page
from app.schemas.service import ServiceRead
from app.services import service_service

router = APIRouter(prefix="/services", tags=["Services"])

SortBy = Literal["name", "price", "created_at"]
SortOrder = Literal["asc", "desc"]
PageParams = Annotated[Pagination, Depends(pagination)]


@router.get(
    "",
    response_model=Page[ServiceRead],
    summary="Browse available services",
    responses={422: {"model": ErrorResponse}},
)
def list_services(
    db: DbSession,
    pg: PageParams,
    search: Annotated[str | None, Query(max_length=100)] = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    sort_by: SortBy = "name",
    sort_order: SortOrder = "asc",
) -> Page[ServiceRead]:
    items, total = service_service.list_public(
        db,
        search=search,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        sort_order=sort_order,
        pg=pg,
    )
    return to_page(items, total, pg)


@router.get(
    "/{service_id}",
    response_model=ServiceRead,
    summary="Service details",
    responses={404: {"model": ErrorResponse}},
)
def get_service(service_id: uuid.UUID, db: DbSession) -> ServiceRead:
    return service_service.get_public(db, service_id)

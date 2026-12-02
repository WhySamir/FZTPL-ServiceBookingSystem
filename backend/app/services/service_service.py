from __future__ import annotations

import logging
import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.core.pagination import Pagination
from app.models.service import Service
from app.repositories.service_repository import service_repository
from app.schemas.service import ServiceCreate, ServiceRead, ServiceUpdate

logger = logging.getLogger(__name__)


def list_public(
    db: Session,
    *,
    search: str | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
    sort_by: str,
    sort_order: str,
    pg: Pagination,
) -> tuple[list[ServiceRead], int]:
    items, total = service_repository.list_services(
        db,
        is_available=True,
        search=search,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=pg.offset,
        limit=pg.limit,
    )
    return [ServiceRead.model_validate(item) for item in items], total


def get_public(db: Session, service_id: uuid.UUID) -> ServiceRead:
    service = service_repository.get(db, service_id)
    if service is None or not service.is_available:
        raise NotFoundError("Service not found.", code="SERVICE_NOT_FOUND")
    return ServiceRead.model_validate(service)


def list_admin(
    db: Session,
    *,
    is_available: bool | None,
    search: str | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
    sort_by: str,
    sort_order: str,
    pg: Pagination,
) -> tuple[list[ServiceRead], int]:
    items, total = service_repository.list_services(
        db,
        is_available=is_available,
        search=search,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=pg.offset,
        limit=pg.limit,
    )
    return [ServiceRead.model_validate(item) for item in items], total


def get_admin(db: Session, service_id: uuid.UUID) -> ServiceRead:
    service = service_repository.get(db, service_id)
    if service is None:
        raise NotFoundError("Service not found.", code="SERVICE_NOT_FOUND")
    return ServiceRead.model_validate(service)


def create(db: Session, payload: ServiceCreate) -> ServiceRead:
    service = Service(
        name=payload.name,
        description=payload.description,
        price=payload.price,
        duration_minutes=payload.duration_minutes,
        is_available=payload.is_available,
    )
    db.add(service)
    try:
        db.flush()
    except Exception:
        db.rollback()
        raise
    db.commit()
    logger.info("created service %s", service.id)
    return ServiceRead.model_validate(service)


def update(db: Session, service_id: uuid.UUID, payload: ServiceUpdate) -> ServiceRead:
    service = service_repository.get(db, service_id)
    if service is None:
        raise NotFoundError("Service not found.", code="SERVICE_NOT_FOUND")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        return ServiceRead.model_validate(service)
    for field, value in changes.items():
        setattr(service, field, value)
    try:
        db.flush()
    except Exception:
        db.rollback()
        raise
    db.commit()
    logger.info("updated service %s", service.id)
    return ServiceRead.model_validate(service)


def deactivate(db: Session, service_id: uuid.UUID) -> None:
    """Soft delete: booking history must survive, so the row is never removed."""
    service = service_repository.get(db, service_id)
    if service is None:
        raise NotFoundError("Service not found.", code="SERVICE_NOT_FOUND")
    if service.is_available:
        service.is_available = False
        db.flush()
        db.commit()
        logger.info("deactivated service %s", service.id)

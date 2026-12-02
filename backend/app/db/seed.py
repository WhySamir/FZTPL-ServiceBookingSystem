"""Idempotent demo seed: get-or-create an admin, a customer and a few services.

Run from the backend directory:

    uv run python -m app.db.seed

Only runs when SEED_DEMO_DATA=true and ENVIRONMENT is local, test or demo.
"""

from __future__ import annotations

import logging
import sys
from decimal import Decimal

from sqlalchemy import select

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.enums import Role
from app.models.service import Service
from app.models.user import User

logger = logging.getLogger(__name__)

DEMO_SERVICES = [
    ("Home Deep Cleaning", "Full interior cleaning for apartments up to 3 rooms.", Decimal("89.00"), 180),
    ("Air Conditioner Service", "Filter cleaning, gas check and performance test.", Decimal("45.50"), 60),
    ("Plumbing Inspection", "Leak detection and minor repairs by a licensed plumber.", Decimal("35.00"), 45),
    ("Electrical Safety Check", "Panel inspection, socket testing and report.", Decimal("60.00"), 90),
    ("Interior Painting", "Two coats of premium paint for one standard room.", Decimal("150.00"), 240),
]


def _get_or_create_user(db, *, email: str, password: str, full_name: str, role: Role) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is not None:
        return user
    user = User(
        email=email.lower(),
        full_name=full_name,
        hashed_password=hash_password(password),
        role=role,
    )
    db.add(user)
    db.flush()
    logger.info("seeded %s %s", role.value.lower(), email.lower())
    return user


def _get_or_create_service(db, name: str, description: str, price: Decimal, duration_minutes: int) -> Service:
    service = db.scalar(select(Service).where(Service.name == name))
    if service is not None:
        return service
    service = Service(
        name=name,
        description=description,
        price=price,
        duration_minutes=duration_minutes,
    )
    db.add(service)
    db.flush()
    logger.info("seeded service %s", name)
    return service


def seed() -> None:
    settings = get_settings()
    with SessionLocal() as db:
        _get_or_create_user(
            db,
            email=settings.SEED_ADMIN_EMAIL,
            password=settings.SEED_ADMIN_PASSWORD,
            full_name=settings.SEED_ADMIN_NAME,
            role=Role.ADMIN,
        )
        _get_or_create_user(
            db,
            email=settings.SEED_CUSTOMER_EMAIL,
            password=settings.SEED_CUSTOMER_PASSWORD,
            full_name=settings.SEED_CUSTOMER_NAME,
            role=Role.CUSTOMER,
        )
        for name, description, price, duration_minutes in DEMO_SERVICES:
            _get_or_create_service(db, name, description, price, duration_minutes)
        db.commit()
    logger.info("seed complete")


def main() -> int:
    configure_logging()
    settings = get_settings()
    if not settings.SEED_DEMO_DATA:
        print("SEED_DEMO_DATA is false; nothing to do.")
        return 0
    if settings.ENVIRONMENT not in {"local", "test", "demo"}:
        print(f"Refusing to seed in ENVIRONMENT={settings.ENVIRONMENT!r}.")
        return 1
    seed()
    print("Demo data seeded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

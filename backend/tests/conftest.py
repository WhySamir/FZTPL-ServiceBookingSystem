"""Test harness: a real PostgreSQL database, migrations as the source of truth.

Isolation is one outer transaction per test with the application's `commit()`
reduced to a savepoint release, so a test never sees another test's rows.
"""

from __future__ import annotations

import os
import uuid

# Cheap bcrypt for the whole suite, before any settings object is created.
os.environ.setdefault("BCRYPT_ROUNDS", "4")
os.environ.setdefault("ENVIRONMENT", "test")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.auth_cookies import ACCESS_COOKIE_NAME, REFRESH_COOKIE_NAME  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Booking, BookingStatus, Role, Service, User  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]
_settings = get_settings()
TEST_URL = os.environ.get("TEST_DATABASE_URL") or _settings.test_database_url


def _fail(message: str) -> None:
    pytest.exit(message, returncode=1)


def _database_name(url: str) -> str:
    return url.rsplit("/", 1)[-1].split("?")[0]


def _ensure_test_database() -> None:
    if not TEST_URL:
        _fail("TEST_DATABASE_URL is not set; refusing to guess a database to drop.")
    if TEST_URL == _settings.database_url:
        _fail("TEST_DATABASE_URL must differ from DATABASE_URL: this suite drops the schema.")
    name = _database_name(TEST_URL)
    if not name.endswith("_test"):
        _fail(f"Refusing to run: test database name {name!r} does not end in '_test'.")

    maintenance_url = TEST_URL.rsplit("/", 1)[0] + "/postgres"
    engine = create_engine(maintenance_url, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    try:
        with engine.connect() as conn:
            exists = conn.execute(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": name}).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{name}"'))
    finally:
        engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def alembic_config() -> Config:
    _ensure_test_database()
    assert TEST_URL is not None

    engine = create_engine(TEST_URL, poolclass=NullPool)
    try:
        with engine.connect() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
            conn.commit()
    finally:
        engine.dispose()

    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", TEST_URL)
    command.upgrade(config, "head")
    return config


@pytest.fixture
def engine():
    assert TEST_URL is not None
    eng = create_engine(TEST_URL, poolclass=NullPool)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine) -> Session:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db: Session):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# --- Factories ----------------------------------------------------------------


def make_user(
    db: Session,
    *,
    email: str | None = None,
    role: Role = Role.CUSTOMER,
    password: str = "Password123!",
    is_active: bool = True,
    full_name: str = "Test User",
) -> User:
    user = User(
        email=(email or f"{uuid.uuid4().hex[:8]}@example.com").lower(),
        full_name=full_name,
        hashed_password=hash_password(password),
        role=role,
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    return user


def make_service(
    db: Session,
    *,
    name: str | None = None,
    price: str = "50.00",
    duration_minutes: int = 60,
    is_available: bool = True,
) -> Service:
    from decimal import Decimal

    service = Service(
        name=name or f"Service {uuid.uuid4().hex[:8]}",
        description="Test service",
        price=Decimal(price),
        duration_minutes=duration_minutes,
        is_available=is_available,
    )
    db.add(service)
    db.commit()
    return service


def make_booking(
    db: Session,
    *,
    user: User,
    service: Service,
    scheduled_at,
    status: BookingStatus = BookingStatus.PENDING,
    price: str = "50.00",
) -> Booking:
    from decimal import Decimal

    booking = Booking(
        user_id=user.id,
        service_id=service.id,
        status=status,
        scheduled_at=scheduled_at,
        price_at_booking=Decimal(price),
    )
    booking.customer = user
    booking.service = service
    db.add(booking)
    db.commit()
    return booking


def login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    origin = "http://localhost:5173"
    response = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
        headers={"Origin": origin},
    )
    assert response.status_code == 200, response.text
    access_token = response.cookies.get(ACCESS_COOKIE_NAME)
    refresh_token = response.cookies.get(REFRESH_COOKIE_NAME)
    assert access_token and refresh_token, "login must set access and refresh cookies"
    return {
        "Cookie": f"{ACCESS_COOKIE_NAME}={access_token}; {REFRESH_COOKIE_NAME}={refresh_token}",
        "Origin": origin,
    }

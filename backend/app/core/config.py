# config.py loads and validates environment settings URL normalization, one Settings
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDER_SECRET = "CI0/w4U^f5691]-kRXjS"



def normalize_db_url(url: str) -> str:
    """Managed Postgres providers hand out postgres:// or postgresql:// URLs.

    SQLAlchemy needs the driver in the URL, so rewrite the bare scheme.
    """
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    ENVIRONMENT: str = "local"
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/booking"
    TEST_DATABASE_URL: str | None = None

    JWT_SECRET_KEY: str = PLACEHOLDER_SECRET
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    # Refresh tokens are opaque random strings, rotated on every use.
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    COOKIE_SECURE: bool | None = None
    BCRYPT_ROUNDS: int = 12

    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    SEED_DEMO_DATA: bool = False
    SEED_ADMIN_EMAIL: str = "admin@example.com"
    SEED_ADMIN_PASSWORD: str = "Admin123!"
    SEED_ADMIN_NAME: str = "Demo Admin"
    SEED_CUSTOMER_EMAIL: str = "customer@example.com"
    SEED_CUSTOMER_PASSWORD: str = "Customer123!"
    SEED_CUSTOMER_NAME: str = "Demo Customer"

    REDIS_URL: str | None = None

    # Payment screenshots: the folder on disk, relative to backend/ unless absolute.
    PAYMENT_PROOF_DIR: str = "var/payment_proofs"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def cookie_secure(self) -> bool:
        if self.COOKIE_SECURE is not None:
            return self.COOKIE_SECURE
        return self.ENVIRONMENT not in {"local", "test"}

    @property
    def payment_proof_dir(self) -> Path:
        directory = Path(self.PAYMENT_PROOF_DIR)
        return directory if directory.is_absolute() else BACKEND_ROOT / directory

    @property
    def database_url(self) -> str:
        return normalize_db_url(self.DATABASE_URL)

    @property
    def test_database_url(self) -> str | None:
        return normalize_db_url(self.TEST_DATABASE_URL) if self.TEST_DATABASE_URL else None

    @model_validator(mode="after")
    def _check_production_secret(self) -> "Settings":
        if self.ENVIRONMENT not in {"local", "test"}:
            if self.JWT_SECRET_KEY in {"", "change-me", PLACEHOLDER_SECRET}:
                raise ValueError("JWT_SECRET_KEY must be set for a deployed environment")
            if len(self.JWT_SECRET_KEY) < 32:
                raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

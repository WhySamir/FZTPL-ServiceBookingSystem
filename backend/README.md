# FastAPI Service Booking Backend — Step-by-Step Learning Guide

This is the detailed backend build walkthrough.
Unless a command explicitly changes directories, run it from `E:\serviceBOsystem\backend`.

> **Status: completed and freshly verified**
> Steps 1–18 are implemented in `E:\serviceBOsystem\backend`.
> PostgreSQL is running; `booking` is at Alembic revision `91f128989fed` with `users`, `services`, `bookings`, and `refresh_tokens`.
> Latest checks: **115 tests passed**; Alembic reports **No new upgrade operations detected**; live API smoke checks succeeded.
> Deferred: Docker, frontend integration, refresh-token cleanup and rate limiting. Security review follow-ups are listed below.
> Deployment guide (Render + Neon + Vercel): `docs/DEPLOYMENT.md`.

## Concept

A service-booking backend: customers book a service at a time slot; admins move bookings through a fixed status lifecycle. Three tables, one real concurrency problem (two people booking the same slot at the same instant), solved at the database level instead of in application code.

## Stack

| Tool              | Role                        | Why this one                                                                                                              |
| ----------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `uv`              | env + deps + Python version | Faster than pip, produces a lock file (no `requirements.txt`), auto-manages `.venv`, can install and pin a Python version |
| FastAPI           | HTTP layer                  | Type-driven validation + OpenAPI docs for free                                                                            |
| SQLAlchemy 2.x    | ORM                         | Typed `Mapped[...]` models, explicit transactions                                                                         |
| PostgreSQL 18     | Database                    | Partial unique indexes, real CHECK constraints, transactional DDL                                                         |
| Alembic           | Migrations                  | Versioned, reviewable, reversible schema changes                                                                          |
| pydantic-settings | Config                      | Typed env vars, one `Settings` object                                                                                     |

> **Note — Local Postgres first**
> Running PostgreSQL 18 as a Windows service (`postgresql-x64-18`) on `localhost:5432`. Docker comes later; layer the complexity instead of debugging Docker and SQLAlchemy on the same day.

## Step 1 — Project and environment

Initial project creation was run once from the repository root (`E:\serviceBOsystem`):

```powershell
uv init backend
cd backend
uv python pin 3.12
uv add fastapi "uvicorn[standard]" sqlalchemy "psycopg[binary]" alembic pydantic-settings pyjwt bcrypt email-validator python-multipart
uv add --dev pytest httpx
```

The project already exists; do not rerun `uv init backend` in the existing backend folder.

Confirmed project state: `.venv/`, `uv.lock`, `.python-version` = 3.12.

Why pin 3.12: the system Python was 3.15, too new for some of the ecosystem. A pinned version means every machine — and CI — resolves the same interpreter.

Run the dev server with:

```powershell
Set-Location E:\serviceBOsystem\backend
uv run uvicorn app.main:app --reload
```

Tests:

```powershell
Set-Location E:\serviceBOsystem\backend
uv run pytest -q
```

`pytest` finds and runs the test files; `-q` keeps output to pass/fail only. Run it after every change — it is what catches regressions.

## Step 2 — Database setup

```powershell
psql -U postgres -h localhost -p 5432
```

- `-U` → user (`postgres`)
- `-h` → host (`localhost`)
- `-p` → port (`5432`)

```sql
CREATE DATABASE booking;
CREATE DATABASE booking_test;
\l
```

Two databases: `booking` to work in and `booking_test` for tests. The test fixture drops and recreates the test database's `public` schema, so never point `TEST_DATABASE_URL` at `booking` or data you need to keep.

## Step 3 — The three-file database layer

```
app/core/config.py   → settings + connection string
app/db/base.py       → the blueprint for tables (Base + naming convention)
app/db/session.py    → engine, SessionLocal, get_db()
```

- **`config.py`** — loads `.env`, validates secrets, exposes `database_url`.
- **`base.py`** — defines what tables/columns look like in Python (`DeclarativeBase` + `MetaData` naming convention).
- **`session.py`** — builds `engine` and `SessionLocal` from the URL, and yields a `db` session per request through `get_db()`.

`.env`:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/booking
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
# Optional: defaults to false for local/test and true for deployed environments.
# COOKIE_SECURE=false
```

> **Warning — The `.env` path trap**
> `config.py` resolves `.env` relative to the file: `Path(__file__).resolve().parents[2]` = `backend/`. Keep `.env` in `backend/`, next to `pyproject.toml`.
> If `.env` is at the repo root instead, `parents[3]` is needed — otherwise pydantic-settings silently finds nothing and falls back to defaults. That is why the first connection attempt failed with `password authentication failed for user "postgres"`: it was using `postgres` (default) because the real password was never read.

> **Important — `DATABASE_URL` must use the driver scheme**
> `postgresql://` → rewritten by `normalize_db_url()` to `postgresql+psycopg://`. Without the `+psycopg` part SQLAlchemy picks the wrong DBAPI. Special characters in the password (`@ : / # %`) must be URL-encoded.

## Step 4 — Verify before building anything

```powershell
uv run python -c "from app.core.config import get_settings; s=get_settings(); print(s.model_config['env_file'], s.ENVIRONMENT, s.BCRYPT_ROUNDS, type(s.BCRYPT_ROUNDS).__name__)"
```

```powershell
uv run python -c "from sqlalchemy import text; from app.db.session import engine; c=engine.connect(); print(c.execute(text('select current_database(), current_user')).fetchone()); c.close()"
```

Expected: `E:\serviceBOsystem\backend\.env`, `local`, `12 int`, and `('booking', 'postgres')`.

> **Tip — Run these from `backend/`**
> `ModuleNotFoundError: No module named 'app'` means you ran from the repo root. Python puts the **current directory** on `sys.path`; `app/` lives in `backend/`. Activating `.venv` does not change your folder. `uv run` already uses `.venv`, so activation is optional.

## Step 5 — Models

```
app/models/
  enums.py     Role, BookingStatus, ALLOWED_TRANSITIONS
  mixins.py    UUIDPrimaryKey, Timestamps
  user.py      users
  service.py   services
  booking.py   bookings
  __init__.py  imports all models
```

### enums.py

`StrEnum`, not `Enum`: a member **is** a `str`, so it goes straight into a `String(20)` column and survives `.value`/serialization with no adapter. The transition map lives here because state rules are domain data — the service layer and the API serializer read the same table instead of duplicating rules.

```python
class BookingStatus(StrEnum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

ALLOWED_TRANSITIONS = {
    BookingStatus.PENDING: frozenset({BookingStatus.CONFIRMED, BookingStatus.CANCELLED}),
    BookingStatus.CONFIRMED: frozenset({BookingStatus.IN_PROGRESS, BookingStatus.CANCELLED}),
    BookingStatus.IN_PROGRESS: frozenset({BookingStatus.COMPLETED}),
    BookingStatus.COMPLETED: frozenset(),
    BookingStatus.CANCELLED: frozenset(),
}
```

### mixins.py

Why UUID PKs: IDs are exposed in URLs, so sequential integers let anyone enumerate `1,2,3` and infer your booking volume. Why `timezone=True` everywhere: a booking is an instant; a naive timestamp becomes a silent bug as soon as the server timezone changes. Why both `default=utcnow` and `server_default=func.now()`: the Python default makes ORM inserts predictable, the server default protects rows inserted by raw SQL.

### user.py

Two CHECKs: `role IN ('CUSTOMER','ADMIN')` makes an invalid role impossible even from `psql`, and `email = lower(email)` kills the `Alice@x.com` vs `alice@x.com` duplicate-account bug at the database level instead of trusting every caller to normalize. `unique=True` becomes `uq_users_email` automatically thanks to the naming convention in `base.py`.

> **Warning — `user.role` is a plain `str` after loading**
> The column is `String(20)`, so SQLAlchemy does not convert it back to a `Role` member. `user.role == Role.ADMIN` still works (value comparison), but `isinstance(user.role, Role)` is `False`. This matters in the auth layer.

### service.py

`Numeric(12, 2)` and never `Float`: binary floats cannot represent `0.10`, so money drifts after enough arithmetic. Composite index `(is_available, name)`: the catalog listing always filters on availability, so this becomes an ordered index scan.

### booking.py — the three decisions that matter

1. **`uq_bookings_active_slot`** — a _partial_ unique index on `(service_id, scheduled_at)` that applies only when `status <> 'CANCELLED'`. This is the real concurrency guard: two requests racing for the same slot, both passing the "is it free?" check, still end with one `IntegrityError` instead of two bookings. It also means cancelling frees the slot without deleting rows. A plain `unique` on those columns would permanently block rebooking after cancellation.
2. **`price_at_booking`** — snapshot the price. If a service price is raised later, historical bookings must not silently change.
3. **`ondelete="RESTRICT"`** — a user or service with bookings cannot be deleted. Soft-disable instead (`is_active=False`, `is_available=False`). Preserves audit history, avoids orphaned FKs.

### models/**init**.py

Import order is load-bearing. `booking.py` refers to `"User"`/`"Service"` as strings, so SQLAlchemy resolves them later from its registry — order doesn't matter there. But Alembic must import **all** model modules, or autogenerate will happily generate a migration that drops the tables it cannot see.

## Step 6 — Check the metadata (before Alembic)

```powershell
uv run python -c "import app.models; from app.db.base import Base; [print(t.name, '->', [c.name for c in t.columns]) for t in Base.metadata.sorted_tables]"
```

Expected: `users`, `services`, `bookings` with all columns. If the list is empty, `models/__init__.py` didn't import the modules.

Check the guard index survived model definition:

```powershell
uv run python -c "from app.models import Booking; [print(i.name, i.unique, i.dialect_options['postgresql'].get('where')) for i in Booking.__table__.indexes]"
```

Expected: `uq_bookings_active_slot True status <> 'CANCELLED'`.

At this point the database still has **0 tables**. Models describe; Alembic applies.

## Step 7 — Alembic: concept

Alembic compares two things:

1. **What Python says** → `Base.metadata`
2. **What Postgres says** → the live `booking` database

`--autogenerate` diffs them and writes a Python file describing the difference. That file is a migration. Nothing touches the DB until `upgrade`.

Why not `Base.metadata.create_all()`: it can only create. It can never alter a column and keeps no history. Alembic gives ordered, reviewable, reversible changes — what you need the day you add `contact_email` to bookings.

## Step 8 — Alembic setup

```powershell
cd E:\serviceBOsystem\backend
uv run alembic init alembic
```

Creates `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/`.

### alembic.ini

Delete/comment the generated `sqlalchemy.url` line. Otherwise `config.get_main_option("sqlalchemy.url")` returns the literal placeholder (`driver://user:pass@localhost/dbname`) and wins over your settings → `Could not parse SQLAlchemy URL`.

Keep these three settings:

```ini
[alembic]
script_location = alembic
prepend_sys_path = .
path_separator = os
```

- `prepend_sys_path = .` → puts `backend/` on `sys.path` so `import app.models` works.
- `path_separator = os` → portable path lists on Windows/Linux. Older Alembic called this `version_path_separator`; 1.20+ deprecates the old name.

Logging sections (`[loggers]`, `[handlers]`, `[formatters]`) can stay at defaults.

### alembic/env.py

```python
from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  (import registers every model on Base.metadata)
from app.core.config import get_settings
from app.db.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _url() -> str:
    """Programmatic override first (tests), then application settings."""
    return config.get_main_option("sqlalchemy.url") or get_settings().database_url


def run_migrations_offline() -> None:
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(_url(), poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

Four deliberate choices:

- **`import app.models`** — the single line that makes autogenerate see the tables. `Base.metadata` is a _registry_ populated as a side effect of importing model modules. Omit it and autogenerate reports "no changes".
- **`_url()` reads settings, not the ini** — one source of truth for the password (`.env`); no credentials in a config file.
- **`poolclass=pool.NullPool`** — Alembic runs once and exits; pooled connections would be left open.
- **`compare_type=True`** — without it, `String(20)` → `String(30)` is silently ignored on the next autogenerate.

## Step 9 — Generate, review, apply

```powershell
uv run alembic current
uv run alembic heads
uv run alembic revision --autogenerate -m "initial schema"
```

Expected detection lines:

```
Detected added table 'services'
Detected added table 'users'
Detected added table 'bookings'
Detected added index 'uq_bookings_active_slot' on '('service_id', 'scheduled_at')'
```

> **Warning — Autogenerate is a draft, not a design**
> Always read the file before `upgrade`. Check:
>
> 1. Three `op.create_table` calls.
> 2. `down_revision = None` (first migration).
> 3. The partial index has `postgresql_where=sa.text("status <> 'CANCELLED'")`.
> 4. Both FKs have `ondelete='RESTRICT'`.
> 5. All five CHECK constraints exist.
>
> If that index renders as a plain unique index, you would permanently block rebooking after cancellation. Fix the file, not the model.

Apply:

```powershell
uv run alembic upgrade head
uv run alembic check
```

`check` must say: `No new upgrade operations detected.` — that is the "model and DB agree" regression test.

## Step 10 — Verified result

Migration: `alembic/versions/06670731699f_initial_schema.py`

```
tables: ['alembic_version', 'bookings', 'services', 'users']
version: 06670731699f
```

The guard index in Postgres:

```sql
CREATE UNIQUE INDEX uq_bookings_active_slot
ON public.bookings USING btree (service_id, scheduled_at)
WHERE ((status)::text <> 'CANCELLED'::text)
```

And the DDL is not just present, it _behaves_:

```
test1 first booking: OK
test1 second booking: BLOCKED by uq_bookings_active_slot
test2 first booking: OK
test2 cancelled: OK
test2 rebook same slot: OK   <-- partial index works
```

The probe ran inside a transaction and rolled back, so the database stayed clean.

## Step 11 — Pydantic schemas

```
app/schemas/
  common.py    Page[T], FieldError, ErrorBody, ErrorResponse
  user.py      UserRegister, UserRead, UserUpdate
  service.py   ServiceCreate, ServiceUpdate, ServiceRead, ServiceSummary
  booking.py   BookingCreate, BookingRead, BookingStatusUpdate, BookingSummary
  stats.py     AdminStats
  token.py     TokenPair, RefreshRequest
```

Three rules shaped these files:

1. **Input and output are different models.** `UserRegister` has a password; `UserRead` never does. `ServiceCreate` has no `id`/timestamps; `ServiceRead` does. One model for both is how passwords leak into responses.
2. **Validation lives at the edge.** `BookingCreate.scheduled_at` is an `AwareDatetime` and a validator enforces an exact 15-minute boundary in the future. A naive datetime is rejected outright — a booking is an instant, not a wall-clock string.
3. **Response models are built from ORM objects.** `model_config = ConfigDict(from_attributes=True)` lets `UserRead.model_validate(user)` read attributes directly; services never hand ORM objects to routers.

```python
class BookingCreate(BaseModel):
    service_id: uuid.UUID
    scheduled_at: AwareDatetime
    contact_phone: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("scheduled_at")
    @classmethod
    def validate_slot(cls, value: dt.datetime) -> dt.datetime:
        value = value.astimezone(dt.timezone.utc)
        if value.second or value.microsecond:
            raise ValueError("scheduled_at must be on an exact 15-minute boundary")
        if value.minute % 15:
            raise ValueError("scheduled_at must be on an exact 15-minute boundary (00, 15, 30 or 45 minutes)")
        if value <= dt.datetime.now(dt.timezone.utc):
            raise ValueError("scheduled_at must be in the future")
        return value
```

> **Warning — bcrypt truncates at 72 bytes**
> `UserRegister` rejects passwords longer than 72 UTF-8 bytes instead of letting bcrypt silently ignore the tail. "Silent truncation" means two different passwords authenticate the same account.

`Page[T]` is a generic so every list endpoint returns the same shape: `items`, `total`, `page`, `page_size`, `pages`. The error models exist so Swagger documents the real envelope, not FastAPI's default `{"detail": ...}`.

## Step 12 — Security: access **and** refresh tokens

`app/core/security.py` contains two different token designs on purpose. Since
the cookie migration, browsers receive both tokens only as **HttpOnly cookies**
(see “Browser delivery” below); token strings are never returned in JSON.

### Access token — stateless JWT

```python
payload = {
    "sub": str(user.id),
    "type": "access",
    "iat": int(now.timestamp()),
    "exp": int(expires_at.timestamp()),
}
token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)
```

- `algorithms=[ALGORITHM]` **pinned** on decode. Never trust the token header's `alg`; that is the classic `alg: none` / algorithm-confusion attack.
- `options={"require": ["exp", "iat", "sub"]}` — a token without an expiry is invalid, not eternal.
- `type` must be `"access"`. A refresh token replayed as a bearer token fails.
- **No role in the token.** `get_current_user` loads the user row every request, so deactivating an account takes effect immediately instead of when the token expires.

### Refresh token — opaque random string, hashed at rest

```python
def create_refresh_token() -> tuple[str, str]:
    raw_token = secrets.token_urlsafe(48)
    return raw_token, hashlib.sha256(raw_token.encode()).hexdigest()
```

Why not a JWT: refresh tokens must be **revocable**. A stateless refresh token can only be invalidated by rotating the signing secret and logging everyone out. Why SHA-256 and not bcrypt: the token is 48 bytes of CSPRNG output, so there is nothing to brute-force; a slow hash would only add latency, and the digest must be deterministic to look the row up by index.

Only the digest is stored. A database dump does not hand out usable sessions.

### Browser delivery — HttpOnly cookies and CSRF

`app/core/auth_cookies.py` is the one place that defines cookie policy:

| Cookie | Path | Lifetime | Flags |
| --- | --- | --- | --- |
| `access_token` | `/api/v1` | `ACCESS_TOKEN_EXPIRE_MINUTES` | `HttpOnly`, `SameSite=Lax`, host-only, `Secure` per settings |
| `refresh_token` | `/api/v1/auth` | `REFRESH_TOKEN_EXPIRE_DAYS` | `HttpOnly`, `SameSite=Lax`, host-only, `Secure` per settings |

`COOKIE_SECURE` overrides the default: `false` for `local`/`test`, `true` for
deployed environments. The refresh cookie is scoped to the auth routes, so it
is not sent with ordinary API calls.

Login returns `UserRead` and sets both cookies. Refresh and logout accept **no
token body** and return `204`; the refresh cookie is read from the request.
Failed refresh/logout responses expire both cookies so the browser cannot keep
replaying a dead session.

`app/api/csrf.py` guards every `/api/v1` route. On unsafe methods (`POST`,
`PUT`, `PATCH`, `DELETE`) that carry an auth cookie, and on
login/refresh/logout, the request must send an `Origin` that exactly matches an
entry in `CORS_ORIGINS`; otherwise it fails with
`403 CSRF_ORIGIN_INVALID` before authentication. Safe methods are unchanged.
`SameSite=Lax` is the second layer.

In deployment, keep the browser talking to one origin by proxying `/api`
through the frontend host (Vercel rewrites, see `docs/DEPLOYMENT.md`). The
cookies stay first-party, so `SameSite=Lax` does not need to become
`SameSite=None` (which Safari and privacy browsers block for third-party
cookies). `CORS_ORIGINS` must still contain the exact frontend origin, because
the CSRF check uses it as the allowlist.

### Rotation and reuse detection

| Event                     | What happens                                                                           |
| ------------------------- | -------------------------------------------------------------------------------------- |
| Login                     | insert a refresh row (digest, `expires_at`) and set HttpOnly auth cookies              |
| Refresh                   | `SELECT ... FOR UPDATE` the row, revoke it, insert a replacement, set rotated cookies   |
| Old token presented twice | it was **rotated** → treat as theft: revoke every active token for that user           |
| Logout                    | revoke that row only; idempotent 204                                                   |
| Logout-all                | revoke every active row for the current user                                           |

The subtle part is telling "rotated" apart from "logged out". Both set `revoked_at`, but only rotation sets `replaced_by_id`. Without that column, logging out one device and then accidentally refreshing with it would revoke every other session — a self-inflicted denial of service. That is why the refresh table needed a second migration.

```
refresh_tokens
  id, user_id -> users.id ON DELETE CASCADE
  token_hash UNIQUE (sha256 hex)
  expires_at, revoked_at
  replaced_by_id -> refresh_tokens.id ON DELETE SET NULL
```

> **Note — Stateless access tokens stay valid until `exp`**
> Revoking a refresh token stops the _next_ pair, not an access token already issued. Accept that trade-off (30-minute window) or add a denylist; a denylist defeats the point of stateless JWTs.

> **Security note — `dummy_verify()`**
> When the email is unknown, login runs a bcrypt verify against a constant hash to reduce email-enumeration timing differences. The current dummy hash uses fewer rounds than normal hashes by default, so timing is not fully equalized yet; see the security follow-ups below.

## Step 13 — Errors, logging, pagination

`app/core/errors.py` defines one hierarchy (`AppError` → `BadRequest`, `Unauthorized`, `Forbidden`, `NotFound`, `Conflict`) and one envelope:

```json
{
  "error": {
    "code": "SERVICE_NOT_FOUND",
    "message": "...",
    "fields": [],
    "request_id": "..."
  }
}
```

Handlers registered on the app:

| Exception                | Result                                                                          |
| ------------------------ | ------------------------------------------------------------------------------- |
| `AppError`               | its status code + stable `code`                                                 |
| `RequestValidationError` | 422 `VALIDATION_ERROR` with per-field messages                                  |
| `StarletteHTTPException` | 404/405/... mapped into the envelope                                            |
| `IntegrityError`         | known constraint → 409; unknown → 500 (never disguise a bug as a user conflict) |
| `Exception`              | 500 `INTERNAL_ERROR`                                                            |

The constraint map is what turns Postgres into API behaviour:

```python
INTEGRITY_CODES = {
    "uq_users_email": ("EMAIL_EXISTS", ...),
    "uq_services_name": ("SERVICE_NAME_EXISTS", ...),
    "uq_bookings_active_slot": ("SLOT_UNAVAILABLE", ...),
}
```

`AppError` is caught **before** the generic handler, so an intentional 409 never becomes a 500.

`RequestIDMiddleware` is a pure ASGI middleware: it reads `X-Request-ID` or generates one, stores it in a `ContextVar`, adds it to every log record and echoes it in the response header. The same id appears in the error body, so a user can quote one string and you can find the log line.

`pagination()` is a dependency (`page ≥ 1`, `1 ≤ page_size ≤ 100`) returning a small dataclass with `offset`/`limit`; `to_page()` computes `pages` and wraps items. List endpoints never re-implement this arithmetic.

## Step 14 — Repositories (queries only, never commit)

```
app/repositories/
  base.py                    escape_like, apply_sort
  user_repository.py         get, get_by_email, list_users
  service_repository.py      get, get_share_locked, get_by_name, list_services
  booking_repository.py      get_with_relations, get_locked, list_bookings,
                             counts_by_status, next_upcoming, sum_by_status, recent
  refresh_token_repository.py get_by_hash, revoke, revoke_all_for_user
```

Decisions worth remembering:

- **`escape_like`** — a search for `100%` must not become a wildcard query. `%`, `_` and `\` are escaped, and every `ilike` passes `escape="\\"`.
- **`apply_sort`** — whitelists columns (`SORTABLE`), defaults to a safe column, and always appends `id ASC` as a tiebreaker. Without the tiebreaker, two rows with the same price can swap between pages and pagination duplicates/loses items.
- **Eager loading** — bookings are read with `selectinload(Booking.service)` and `selectinload(Booking.customer)`. Serializing `BookingRead` touches both relations; lazy loading would fire two extra queries per row.
- **Two lock strengths**:
  - `get_share_locked` → `FOR SHARE` when creating a booking. Many bookings can proceed in parallel; deactivating the service waits.
  - `get_locked` → `FOR UPDATE` when changing a booking's status or cancelling. Two admins clicking "Confirm" serialize, and the second sees the new state.
- **No `commit()` anywhere in this layer.** The service owns the transaction.
- **Counts** use `select(func.count()).select_from(stmt.subquery())` so filters and pagination totals cannot disagree. Money sums use `func.coalesce(func.sum(...), 0)` and return `Decimal`.

## Step 15 — Services (business rules + transaction boundary)

```
auth_service.py       register, authenticate, issue_tokens, rotate_refresh_token, logout
service_service.py    public/admin listing, create, update, deactivate
booking_service.py    create, list, get, cancel, admin transitions, summary
user_service.py       list users, activate/deactivate
stats_service.py      dashboard aggregates
```

The important behaviours:

- **Register ignores a supplied `role`.** Self-service signup is always `CUSTOMER`; only the database seed creates an admin. Otherwise `{"role": "ADMIN"}` in the body is a privilege-escalation bug.
- **Creation calls `db.flush()`, not `db.commit()` at the wrong moment.** The flush is where `uq_bookings_active_slot` raises; the global handler turns that `IntegrityError` into `409 SLOT_UNAVAILABLE`. The commit follows inside the use-case. This is the difference between "check then insert" (racy) and "let the database decide" (correct).
- **Owner scoping happens in the query.** A customer's list filters `user_id = current_user.id`. Fetching by id and comparing in Python is easy to forget on a new endpoint.
- **Another customer's booking is 404, not 403.** A 403 confirms the row exists; a 404 leaks nothing.
- **Cancel checks the window.** The transition `CANCELLED` is legal from `PENDING`/`CONFIRMED`, but the customer path also requires `scheduled_at > now`; otherwise `409 CANCELLATION_WINDOW_CLOSED`. Admin cancellation may cancel a past booking.
- **One transition table, two audiences.** `ALLOWED_TRANSITIONS` is the single source of truth. `to_read(booking, role=...)` attaches either `can_cancel` (customer) or `allowed_next_statuses` (admin) — never both, so a customer response cannot leak admin actions.
- **`price_at_booking` is copied at creation**, and revenue counts only `COMPLETED` bookings, not the pipeline.

## Step 16 — Routers and dependencies

`app/api/deps.py`:

```python
access_cookie_scheme = APIKeyCookie(name="access_token", auto_error=False)

require_customer = _role_guard(Role.CUSTOMER)
require_admin = _role_guard(Role.ADMIN)

CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentCustomer = Annotated[User, Depends(require_customer)]
CurrentAdmin = Annotated[User, Depends(require_admin)]
DbSession = Annotated[Session, Depends(get_db)]
```

- `APIKeyCookie` reads the HttpOnly `access_token` cookie; there is no bearer
  fallback in the browser auth contract.
- `auto_error=False` so a missing cookie produces **our** envelope
  (`TOKEN_MISSING`), not FastAPI's generic 401.
- `_role_guard` is a dependency factory: `require_admin` validates the token, loads the user, checks `is_active`, then checks the role. Routers declare access in the signature — `admin: CurrentAdmin` — and cannot forget it.
- The router wraps CSRF validation in `Depends(require_trusted_origin)`, so every
  cookie-authenticated mutation checks `Origin` before the route body runs.
- Swagger's **Authorize** button is gone. To use the docs, call
  `POST /api/v1/auth/login` from the same API origin (add that origin to
  `CORS_ORIGINS`, for example `http://localhost:8000`) and let the browser
  cookie jar carry the session. Non-browser clients must use a cookie jar
  (`curl -c/-b`) and send a trusted `Origin` header.

Route details that matter:

- `/bookings/summary` is declared **before** `/bookings/{booking_id}`. FastAPI matches in declaration order; otherwise `summary` is parsed as a UUID and returns 422.
- `response_model_exclude_none=True` on booking responses keeps `can_cancel` / `allowed_next_statuses` out entirely instead of sending `null`.
- Admin endpoints live under `/admin/...`; a customer hitting them gets `403 FORBIDDEN` from the guard, not a 404.
- Routers import services only. No router touches a repository or a model.

## Step 17 — App wiring, migrations, seed, tests

`app/main.py` creates the app through `create_app()`: logging, `RequestIDMiddleware`, CORS from settings, exception handlers, `/api/v1` router, `/health` (liveness) and `/health/ready` (runs `SELECT 1`).

Two follow-up migrations:

| Revision       | Contents                                                     |
| -------------- | ------------------------------------------------------------ |
| `433e974a905e` | `refresh_tokens` table (FK to users, unique digest, indexes) |
| `91f128989fed` | `replaced_by_id` self-FK used by reuse detection             |

The seed (`app/db/seed.py`) is idempotent: get-or-create an admin, a customer and five services. It refuses to run unless `SEED_DEMO_DATA=true` and the environment is `local`/`test`/`demo`.

Test layout:

```
tests/conftest.py              real Postgres, migrations, savepoint isolation, factories
tests/unit/                    security, slot validation, transition matrix
tests/integration/             auth (incl. refresh rotation), services, bookings,
                               admin, health, schema drift, concurrency
```

How isolation works: one outer transaction per test, and the session uses `join_transaction_mode="create_savepoint"`, so the application's `commit()` releases a savepoint instead of committing for real. The outer transaction is rolled back at the end.

Concurrency tests are the exception — they need **separate connections**, so they create rows for real and truncate `bookings, refresh_tokens, services, users CASCADE` afterwards.

`tests/integration/test_schema_drift.py` is three lines:

```python
def test_models_and_migrations_agree(alembic_config) -> None:
    command.check(alembic_config)
```

It fails the suite the moment a model changes without a migration.

## Step 18 — Verified result

```
PostgreSQL service: Running
connection: ('booking', 'postgres')
tables: ['alembic_version', 'bookings', 'refresh_tokens', 'services', 'users']
alembic current: 91f128989fed (head)
alembic check: No new upgrade operations detected.
pytest: 115 passed
```

These checks were rerun after PostgreSQL was started. If the Windows service is stopped in a later session, start it before database checks:

```powershell
Start-Service postgresql-x64-18
```

Real HTTP smoke test against `booking` (not the test database):

```
admin login: 200 ADMIN + HttpOnly access_token/refresh_token cookies (no token JSON)
admin/me: ADMIN
services: 5
create booking: 201 PENDING 45.50
refresh: 204              # rotated cookie pair
me with rotated access: 200
cancel: 200 CANCELLED
untrusted Origin mutation: 403 CSRF_ORIGIN_INVALID
logout: 204               # both cookies expired
```

Both halves of the security requirement are live: a short-lived access cookie
for every request, and a revocable, rotating refresh cookie to obtain the next
pair. Cookie values never appear in response bodies.

## Common mistakes hit (real, in order)

| Symptom                                                                 | Cause                                                                                   | Fix                                                                                                                                                |
| ----------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `password authentication failed for user "postgres"`                    | `parents[3]` pointed at repo root, `.env` was in `backend/`, so defaults were used      | Align `parents[N]` with the actual `.env` location                                                                                                 |
| `NameError: name 'BACKEND_ROOT' is not defined`                         | Renamed the constant on one line only                                                   | Use the same name at definition and use site                                                                                                       |
| `ModuleNotFoundError: No module named 'app'`                            | Ran Python from the repo root                                                           | `cd backend` first                                                                                                                                 |
| Autogenerate produced `pass` (empty migration, ~742 B)                  | `env.py` lacked `import app.models`, so `Base.metadata` was empty                       | Add the import; regenerate                                                                                                                         |
| `Can't locate revision identified by 'a42c5a83078f'`                    | Deleted an empty revision **after** it had been stamped into `alembic_version`          | Only remove a version stamp after confirming that revision had no DDL and no shared database depends on it; never erase applied production history |
| PowerShell syntax errors in `python -c "..."`                           | PS 5.1 mangles nested double quotes                                                     | Pipe a here-string: `@'...'@ \| uv run python -`                                                                                                   |
| Refreshing after logout returned 401 **and** killed every other session | reuse detection could not tell "rotated" from "logged out", so it treated both as theft | store `replaced_by_id`; only revoke the family when the token was rotated                                                                          |
| `(555) 123-4567` rejected as a phone number                             | regex required the first character to be a digit or `+`                                 | allow a leading `(`: `\+?[0-9(][0-9 ()\-]{5,30}`                                                                                                   |
| Alembic warns `No path_separator found ... falling back to legacy`      | Alembic 1.20 renamed `version_path_separator`                                           | use `path_separator = os` in `alembic.ini`                                                                                                         |
| PyJWT `InsecureKeyLengthWarning: key is 20 bytes`                       | short dev secret                                                                        | use 32+ random characters; the config validator enforces this outside local/test                                                                   |

> **Tip — Empty migration is usually a model-registration problem**
> Autogenerate diffing against an empty `Base.metadata`. The answer is never "Alembic is broken" — it is "the models were not imported".

## Cheat sheet

```powershell
cd E:\serviceBOsystem\backend          # everything runs from here

uv run uvicorn app.main:app --reload
uv run pytest -q

uv run alembic current                 # applied revision (from DB)
uv run alembic heads                   # newest revision (from files)
uv run alembic revision --autogenerate -m "message"
uv run alembic upgrade head
uv run alembic check                   # drift detector
uv run alembic downgrade -1            # undo one

uv run python -m app.db.seed           # idempotent demo users + services

psql -U postgres -h localhost -p 5432 -d booking
#  \dt   \d bookings   \di
```

Auth over HTTP with a cookie jar (PowerShell; `curl.exe` avoids the `curl` alias).
Login, refresh, logout, and every cookie-authenticated mutation need a trusted
`Origin`; without one the API returns `403 CSRF_ORIGIN_INVALID` by design:

```powershell
$session = Join-Path $env:TEMP "svc-cookies.txt"

curl.exe -s -c $session -X POST http://localhost:8000/api/v1/auth/login `
  -H "Origin: http://localhost:5173" `
  -d "username=customer@example.com" -d "password=Customer123!"

curl.exe -s -b $session http://localhost:8000/api/v1/auth/me

curl.exe -s -b $session -c $session -X POST http://localhost:8000/api/v1/auth/refresh `
  -H "Origin: http://localhost:5173"

curl.exe -s -b $session -c $session -X POST http://localhost:8000/api/v1/auth/logout `
  -H "Origin: http://localhost:5173"
```

## Current progress

- [x] uv project, Python 3.12, dependencies
- [x] Local PostgreSQL 18, `booking` + `booking_test`
- [x] `config.py` / `base.py` / `session.py`, `.env` wired
- [x] Engine connects as `postgres` to `booking`
- [x] Models: `enums`, `mixins`, `user`, `service`, `booking`, `refresh_token`
- [x] `uq_bookings_active_slot` verified in models and in Postgres
- [x] Alembic initialized, `env.py` wired to settings + models
- [x] Migration `06670731699f` generated, reviewed, applied
- [x] `alembic check` clean; duplicate-booking guard proven
- [x] Pydantic schemas (`Create` / `Update` / `Read`) per entity
- [x] Security: bcrypt hashing, JWT access tokens, rotating refresh tokens
- [x] Repositories: user, service, booking, refresh token
- [x] Booking service: transition matrix, `IntegrityError` → HTTP 409 mapping
- [x] Routers + dependencies (`get_db`, `current_user`, `require_admin`)
- [x] Auth tests (including rotation and reuse detection) and concurrency tests
- [x] Seeding script for demo data
- [x] Migrations `433e974a905e` (refresh tokens) and `91f128989fed` (replaced_by_id)
- [x] 115 tests passing; live smoke test against `booking`

## Next (deferred on purpose)

- [ ] Docker Compose for Postgres + API
- [ ] Scheduled cleanup of expired/revoked refresh tokens
- [ ] Rate limiting on `/auth/login` and `/auth/refresh`
- [x] Frontend (Vite/React) consuming these endpoints
- [ ] Align the dummy bcrypt verification cost with the real-password cost (currently lower by default)
- [ ] Decide whether deactivating an account should revoke its refresh sessions

> **Security review note**
> Inactive users are blocked from refreshing while disabled, but their existing unexpired refresh tokens may become usable again if reactivated. Decide policy and revoke tokens during deactivation if that is intended. Dummy bcrypt verification reduces email-enumeration timing differences, but currently uses fewer rounds than a normal password hash by default.

## Related Topics

- Docker Compose — containerize Postgres later
- Neon Setup — managed Postgres option
- Development Hub
- Django Fundamentals — same ORM/request ideas, different framework

## References

- SQLAlchemy 2.0 ORM: <https://docs.sqlalchemy.org/en/20/orm/>
- Alembic tutorial: <https://alembic.sqlalchemy.org/en/latest/tutorial.html>
- FastAPI: <https://fastapi.tiangolo.com/>
- pydantic-settings: <https://docs.pydantic.dev/latest/concepts/pydantic_settings/>
- PostgreSQL partial indexes: <https://www.postgresql.org/docs/current/indexes-partial.html>

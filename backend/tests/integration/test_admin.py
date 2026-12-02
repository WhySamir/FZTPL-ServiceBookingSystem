from __future__ import annotations

import datetime as dt

from app.models.enums import BookingStatus, Role
from tests.conftest import login_headers, make_booking, make_service, make_user


def _admin(client, db):
    user = make_user(db, role=Role.ADMIN)
    return user, login_headers(client, user.email, "Password123!")


def test_admin_lists_and_filters_all_customer_bookings(client, db) -> None:
    admin, headers = _admin(client, db)
    service = make_service(db)
    first = make_user(db, role=Role.CUSTOMER)
    second = make_user(db, role=Role.CUSTOMER)
    day = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=5)
    make_booking(db, user=first, service=service, scheduled_at=day.replace(hour=9, minute=0, second=0, microsecond=0))
    make_booking(
        db,
        user=second,
        service=service,
        scheduled_at=day.replace(hour=15, minute=0, second=0, microsecond=0),
        status=BookingStatus.CONFIRMED,
    )

    everything = client.get("/api/v1/admin/bookings", headers=headers).json()
    assert everything["total"] == 2

    confirmed = client.get("/api/v1/admin/bookings", params={"status": "CONFIRMED"}, headers=headers).json()
    assert confirmed["total"] == 1
    assert confirmed["items"][0]["status"] == "CONFIRMED"
    assert confirmed["items"][0]["customer"]["email"] == second.email


def test_date_filter_includes_the_whole_utc_day(client, db) -> None:
    _, headers = _admin(client, db)
    service = make_service(db)
    user = make_user(db, role=Role.CUSTOMER)
    target_day = dt.date(2026, 6, 15)
    make_booking(
        db,
        user=user,
        service=service,
        scheduled_at=dt.datetime(2026, 6, 15, 23, 30, tzinfo=dt.timezone.utc),
    )
    response = client.get(
        "/api/v1/admin/bookings",
        params={"date_from": target_day.isoformat(), "date_to": target_day.isoformat()},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_admin_user_list_and_filters(client, db) -> None:
    _, headers = _admin(client, db)
    make_user(db, role=Role.CUSTOMER, email="listed@example.com")
    response = client.get("/api/v1/admin/users", params={"role": "CUSTOMER", "search": "listed"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["email"] == "listed@example.com"


def test_admin_cannot_deactivate_themselves(client, db) -> None:
    admin, headers = _admin(client, db)
    response = client.patch(f"/api/v1/admin/users/{admin.id}", headers=headers, json={"is_active": False})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CANNOT_DEACTIVATE_SELF"


def test_deactivated_user_cannot_use_an_existing_token(client, db) -> None:
    admin, headers = _admin(client, db)
    customer = make_user(db, role=Role.CUSTOMER)
    customer_headers = login_headers(client, customer.email, "Password123!")

    assert client.patch(f"/api/v1/admin/users/{customer.id}", headers=headers, json={"is_active": False}).status_code == 200
    response = client.get("/api/v1/auth/me", headers=customer_headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "INACTIVE_USER"


def test_stats_split_revenue_and_pipeline(client, db) -> None:
    _, headers = _admin(client, db)
    service = make_service(db)
    user = make_user(db, role=Role.CUSTOMER)
    day = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=2)
    make_booking(db, user=user, service=service, scheduled_at=day, status=BookingStatus.COMPLETED, price="100.00")
    make_booking(
        db,
        user=user,
        service=make_service(db),
        scheduled_at=day + dt.timedelta(minutes=15),
        status=BookingStatus.CANCELLED,
        price="100.00",
    )
    make_booking(
        db,
        user=user,
        service=make_service(db),
        scheduled_at=day + dt.timedelta(minutes=30),
        status=BookingStatus.CONFIRMED,
        price="40.00",
    )

    stats = client.get("/api/v1/admin/stats", headers=headers)
    assert stats.status_code == 200
    body = stats.json()
    assert body["revenue"] == "100.00"  # completed only
    assert body["pipeline_confirmed"] == "40.00"
    assert body["status_counts"]["COMPLETED"] == 1
    assert len(body["recent_bookings"]) == 3
    assert "can_cancel" not in body["recent_bookings"][0]


def test_customer_is_forbidden_everywhere_under_admin(client, db) -> None:
    user = make_user(db, role=Role.CUSTOMER)
    headers = login_headers(client, user.email, "Password123!")
    for path in ["/api/v1/admin/services", "/api/v1/admin/bookings", "/api/v1/admin/users", "/api/v1/admin/stats"]:
        response = client.get(path, headers=headers)
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "FORBIDDEN"

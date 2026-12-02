from __future__ import annotations

import datetime as dt

from app.models.enums import BookingStatus, Role
from tests.conftest import login_headers, make_booking, make_service, make_user


def _slot(days: int = 1, minute: int = 0) -> dt.datetime:
    base = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)
    return base.replace(hour=10, minute=minute, second=0, microsecond=0)


def _customer(client, db, email: str | None = None):
    user = make_user(db, role=Role.CUSTOMER, email=email)
    return user, login_headers(client, user.email, "Password123!")


def _admin(client, db) -> dict[str, str]:
    user = make_user(db, role=Role.ADMIN)
    return login_headers(client, user.email, "Password123!")


def test_create_booking_starts_pending_and_copies_the_price(client, db) -> None:
    user, headers = _customer(client, db)
    service = make_service(db, price="75.00")
    response = client.post(
        "/api/v1/bookings",
        headers=headers,
        json={"service_id": str(service.id), "scheduled_at": _slot().isoformat(), "notes": "Please call first"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["price_at_booking"] == "75.00"
    assert body["can_cancel"] is True
    assert "allowed_next_statuses" not in body  # customer responses never carry admin hints


def test_duplicate_slot_is_rejected(client, db) -> None:
    _, first = _customer(client, db)
    _, second = _customer(client, db)
    service = make_service(db)
    payload = {"service_id": str(service.id), "scheduled_at": _slot(minute=30).isoformat()}
    assert client.post("/api/v1/bookings", headers=first, json=payload).status_code == 201
    duplicate = client.post("/api/v1/bookings", headers=second, json=payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "SLOT_UNAVAILABLE"


def test_unaligned_slot_is_a_validation_error(client, db) -> None:
    _, headers = _customer(client, db)
    service = make_service(db)
    payload = {"service_id": str(service.id), "scheduled_at": _slot(minute=17).isoformat()}
    response = client.post("/api/v1/bookings", headers=headers, json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_inactive_service_cannot_be_booked(client, db) -> None:
    _, headers = _customer(client, db)
    service = make_service(db, is_available=False)
    response = client.post(
        "/api/v1/bookings",
        headers=headers,
        json={"service_id": str(service.id), "scheduled_at": _slot().isoformat()},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_missing_service_is_404(client, db) -> None:
    _, headers = _customer(client, db)
    response = client.post(
        "/api/v1/bookings",
        headers=headers,
        json={"service_id": "11111111-1111-1111-1111-111111111111", "scheduled_at": _slot().isoformat()},
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SERVICE_NOT_FOUND"


def test_customer_can_cancel_pending_and_confirmed_but_not_twice(client, db) -> None:
    user, headers = _customer(client, db)
    service = make_service(db)
    created = client.post(
        "/api/v1/bookings", headers=headers, json={"service_id": str(service.id), "scheduled_at": _slot().isoformat()}
    )
    booking_id = created.json()["id"]

    first = client.post(f"/api/v1/bookings/{booking_id}/cancel", headers=headers)
    assert first.status_code == 200
    assert first.json()["status"] == "CANCELLED"
    assert first.json()["cancelled_at"] is not None
    assert first.json()["can_cancel"] is False

    again = client.post(f"/api/v1/bookings/{booking_id}/cancel", headers=headers)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_cancellation_window_closes_at_the_appointment(client, db) -> None:
    user, headers = _customer(client, db)
    service = make_service(db)
    past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)
    booking = make_booking(db, user=user, service=service, scheduled_at=past, status=BookingStatus.CONFIRMED)

    response = client.post(f"/api/v1/bookings/{booking.id}/cancel", headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CANCELLATION_WINDOW_CLOSED"


def test_another_customers_booking_is_a_404(client, db) -> None:
    owner, _ = _customer(client, db)
    _, intruder_headers = _customer(client, db)
    service = make_service(db)
    booking = make_booking(db, user=owner, service=service, scheduled_at=_slot())

    assert client.get(f"/api/v1/bookings/{booking.id}", headers=intruder_headers).status_code == 404
    assert client.post(f"/api/v1/bookings/{booking.id}/cancel", headers=intruder_headers).status_code == 404

    listing = client.get("/api/v1/bookings", headers=intruder_headers).json()
    assert listing["total"] == 0


def test_full_lifecycle_through_admin(client, db) -> None:
    _, customer_headers = _customer(client, db)
    admin_headers = _admin(client, db)
    service = make_service(db)
    created = client.post(
        "/api/v1/bookings", headers=customer_headers, json={"service_id": str(service.id), "scheduled_at": _slot(2).isoformat()}
    )
    booking_id = created.json()["id"]

    detail = client.get(f"/api/v1/admin/bookings/{booking_id}", headers=admin_headers).json()
    assert detail["allowed_next_statuses"] == ["CANCELLED", "CONFIRMED"]
    assert "can_cancel" not in detail

    for target, expected in [
        ("CONFIRMED", ["CANCELLED", "IN_PROGRESS"]),
        ("IN_PROGRESS", ["COMPLETED"]),
        ("COMPLETED", []),
    ]:
        response = client.patch(
            f"/api/v1/admin/bookings/{booking_id}/status", headers=admin_headers, json={"status": target}
        )
        assert response.status_code == 200, response.text
        assert response.json()["status"] == target
        assert response.json()["allowed_next_statuses"] == expected

    terminal = client.patch(
        f"/api/v1/admin/bookings/{booking_id}/status", headers=admin_headers, json={"status": "CANCELLED"}
    )
    assert terminal.status_code == 409
    assert terminal.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_same_status_update_is_rejected(client, db) -> None:
    _, headers = _customer(client, db)
    admin_headers = _admin(client, db)
    service = make_service(db)
    created = client.post(
        "/api/v1/bookings", headers=headers, json={"service_id": str(service.id), "scheduled_at": _slot().isoformat()}
    )
    response = client.patch(
        f"/api/v1/admin/bookings/{created.json()['id']}/status", headers=admin_headers, json={"status": "PENDING"}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_admin_can_cancel_a_past_confirmed_booking(client, db) -> None:
    user, _ = _customer(client, db)
    admin_headers = _admin(client, db)
    service = make_service(db)
    past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
    booking = make_booking(db, user=user, service=service, scheduled_at=past, status=BookingStatus.CONFIRMED)

    response = client.patch(
        f"/api/v1/admin/bookings/{booking.id}/status", headers=admin_headers, json={"status": "CANCELLED"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_a_cancelled_booking_frees_its_slot(client, db) -> None:
    _, first = _customer(client, db)
    _, second = _customer(client, db)
    service = make_service(db)
    payload = {"service_id": str(service.id), "scheduled_at": _slot(3, 45).isoformat()}

    created = client.post("/api/v1/bookings", headers=first, json=payload)
    client.post(f"/api/v1/bookings/{created.json()['id']}/cancel", headers=first)
    rebooked = client.post("/api/v1/bookings", headers=second, json=payload)
    assert rebooked.status_code == 201


def test_price_at_booking_survives_a_service_price_change(client, db) -> None:
    _, headers = _customer(client, db)
    admin_headers = _admin(client, db)
    service = make_service(db, price="20.00")
    created = client.post(
        "/api/v1/bookings", headers=headers, json={"service_id": str(service.id), "scheduled_at": _slot().isoformat()}
    )

    client.patch(f"/api/v1/admin/services/{service.id}", headers=admin_headers, json={"price": "999.00"})
    detail = client.get(f"/api/v1/bookings/{created.json()['id']}", headers=headers)
    assert detail.json()["price_at_booking"] == "20.00"


def test_summary_route_is_not_captured_by_the_id_route(client, db) -> None:
    _, headers = _customer(client, db)
    response = client.get("/api/v1/bookings/summary", headers=headers)
    assert response.status_code == 200
    assert set(response.json()["counts"]) == {status.value for status in BookingStatus}


def test_admin_cannot_use_customer_booking_routes(client, db) -> None:
    admin_headers = _admin(client, db)
    assert client.get("/api/v1/bookings", headers=admin_headers).status_code == 403
    assert client.get("/api/v1/bookings/summary", headers=admin_headers).status_code == 403

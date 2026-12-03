from __future__ import annotations

import base64
import datetime as dt

from app.core.config import get_settings
from app.models.enums import Role
from tests.conftest import login_headers, make_service, make_user

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _slot(days: int = 1) -> dt.datetime:
    base = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)
    return base.replace(hour=10, minute=0, second=0, microsecond=0)


def _customer(client, db):
    user = make_user(db, role=Role.CUSTOMER)
    return user, login_headers(client, user.email, "Password123!")


def _admin(client, db) -> dict[str, str]:
    user = make_user(db, role=Role.ADMIN)
    return login_headers(client, user.email, "Password123!")


def _booking(client, headers, service) -> str:
    created = client.post(
        "/api/v1/bookings",
        headers=headers,
        json={"service_id": str(service.id), "scheduled_at": _slot().isoformat()},
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_customer_uploads_a_screenshot_and_admin_reads_it(client, db, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "PAYMENT_PROOF_DIR", str(tmp_path))
    _, customer_headers = _customer(client, db)
    admin_headers = _admin(client, db)
    booking_id = _booking(client, customer_headers, make_service(db))

    uploaded = client.post(
        f"/api/v1/bookings/{booking_id}/payment-proof",
        headers=customer_headers,
        files={"file": ("paid.png", PNG, "image/png")},
    )
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["has_payment_proof"] is True
    assert uploaded.json()["payment_proof_uploaded_at"] is not None

    # The bytes live in the configured folder, not in the database.
    stored = list(tmp_path.iterdir())
    assert len(stored) == 1
    assert stored[0].read_bytes() == PNG
    assert stored[0].name.endswith(".png")

    proof = client.get(f"/api/v1/admin/bookings/{booking_id}/payment-proof", headers=admin_headers)
    assert proof.status_code == 200, proof.text
    body = proof.json()
    assert body["content_type"] == "image/png"
    assert body["filename"] == stored[0].name
    prefix, encoded = body["data_url"].split(",", 1)
    assert prefix == "data:image/png;base64"
    assert base64.b64decode(encoded) == PNG


def test_a_rejected_upload_leaves_the_booking_without_a_proof(client, db, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "PAYMENT_PROOF_DIR", str(tmp_path))
    _, headers = _customer(client, db)
    booking_id = _booking(client, headers, make_service(db))

    response = client.post(
        f"/api/v1/bookings/{booking_id}/payment-proof",
        headers=headers,
        files={"file": ("paid.pdf", b"%PDF-1.4 not an image", "image/png")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "PAYMENT_PROOF_TYPE_INVALID"

    detail = client.get(f"/api/v1/bookings/{booking_id}", headers=headers).json()
    assert detail["has_payment_proof"] is False
    assert list(tmp_path.iterdir()) == []


def test_another_customer_cannot_upload_or_read_the_proof(client, db, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "PAYMENT_PROOF_DIR", str(tmp_path))
    _, owner_headers = _customer(client, db)
    _, intruder_headers = _customer(client, db)
    booking_id = _booking(client, owner_headers, make_service(db))
    client.post(
        f"/api/v1/bookings/{booking_id}/payment-proof",
        headers=owner_headers,
        files={"file": ("paid.png", PNG, "image/png")},
    )

    assert (
        client.get(f"/api/v1/bookings/{booking_id}/payment-proof", headers=intruder_headers).status_code
        == 404
    )
    intruder_upload = client.post(
        f"/api/v1/bookings/{booking_id}/payment-proof",
        headers=intruder_headers,
        files={"file": ("paid.png", PNG, "image/png")},
    )
    assert intruder_upload.status_code == 404

from __future__ import annotations

from app.models.enums import Role
from tests.conftest import login_headers, make_service, make_user


def _admin(client, db) -> dict[str, str]:
    user = make_user(db, role=Role.ADMIN)
    return login_headers(client, user.email, "Password123!")


def _customer(client, db) -> dict[str, str]:
    user = make_user(db, role=Role.CUSTOMER)
    return login_headers(client, user.email, "Password123!")


def test_public_list_hides_inactive_services(client, db) -> None:
    make_service(db, name="Visible", is_available=True)
    make_service(db, name="Hidden", is_available=False)
    response = client.get("/api/v1/services")
    assert response.status_code == 200
    names = [item["name"] for item in response.json()["items"]]
    assert "Visible" in names
    assert "Hidden" not in names


def test_public_detail_of_inactive_service_is_404(client, db) -> None:
    service = make_service(db, is_available=False)
    response = client.get(f"/api/v1/services/{service.id}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SERVICE_NOT_FOUND"


def test_admin_can_create_update_deactivate_and_reactivate(client, db) -> None:
    headers = _admin(client, db)
    created = client.post(
        "/api/v1/admin/services",
        headers=headers,
        json={"name": "Window Cleaning", "description": "Glass", "price": "39.99", "duration_minutes": 45},
    )
    assert created.status_code == 201, created.text
    service_id = created.json()["id"]
    assert created.json()["price"] == "39.99"

    patched = client.patch(f"/api/v1/admin/services/{service_id}", headers=headers, json={"price": "44.00"})
    assert patched.status_code == 200
    assert patched.json()["price"] == "44.00"

    assert client.delete(f"/api/v1/admin/services/{service_id}", headers=headers).status_code == 204
    assert client.delete(f"/api/v1/admin/services/{service_id}", headers=headers).status_code == 204  # idempotent
    assert client.get(f"/api/v1/services/{service_id}").status_code == 404

    admin_detail = client.get(f"/api/v1/admin/services/{service_id}", headers=headers)
    assert admin_detail.status_code == 200
    assert admin_detail.json()["is_available"] is False

    restored = client.patch(f"/api/v1/admin/services/{service_id}", headers=headers, json={"is_available": True})
    assert restored.status_code == 200
    assert client.get(f"/api/v1/services/{service_id}").status_code == 200


def test_duplicate_service_name_conflicts(client, db) -> None:
    headers = _admin(client, db)
    body = {"name": "Unique Name", "price": "10.00", "duration_minutes": 30}
    assert client.post("/api/v1/admin/services", headers=headers, json=body).status_code == 201
    duplicate = client.post("/api/v1/admin/services", headers=headers, json=body)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "SERVICE_NAME_EXISTS"


def test_catalogue_filters_sorting_and_pagination(client, db) -> None:
    make_service(db, name="Alpha Cleaning", price="10.00")
    make_service(db, name="Beta Cleaning", price="500.00")
    make_service(db, name="Gamma Repair", price="60.00")

    cheap = client.get("/api/v1/services", params={"max_price": "100"}).json()["items"]
    assert {item["name"] for item in cheap} == {"Alpha Cleaning", "Gamma Repair"}

    searched = client.get("/api/v1/services", params={"search": "clean"}).json()["items"]
    assert {item["name"] for item in searched} == {"Alpha Cleaning", "Beta Cleaning"}

    descending = client.get("/api/v1/services", params={"sort_by": "price", "sort_order": "desc"}).json()["items"]
    assert [item["name"] for item in descending][:2] == ["Beta Cleaning", "Gamma Repair"]

    page = client.get("/api/v1/services", params={"page": 2, "page_size": 2, "sort_by": "name"}).json()
    assert page["page"] == 2
    assert page["page_size"] == 2
    assert page["total"] == 3
    assert len(page["items"]) == 1


def test_customer_cannot_reach_admin_service_routes(client, db) -> None:
    headers = _customer(client, db)
    assert client.get("/api/v1/admin/services", headers=headers).status_code == 403
    assert client.post("/api/v1/admin/services", headers=headers, json={"name": "x"}).status_code == 403

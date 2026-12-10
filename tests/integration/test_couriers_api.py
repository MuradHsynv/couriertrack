"""HTTP tests for POST /couriers, GET /couriers and PATCH /couriers/{id} (R2-S3).

Requests run through the real app and PostgreSQL, but get_db is overridden
with a rolled-back session, and the ActiveOrderCounter with a fake until
orders/repository.py exists (Day 3).
"""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from couriertrack.main import app
from couriertrack.shared.db import get_db
from couriertrack.shared.dependencies import get_active_order_counter


class FakeCounter:
    def __init__(self, active: int) -> None:
        self.active = active

    def count_active_orders(self, courier_id) -> int:
        return self.active


@pytest.fixture
def api(session):
    """TestClient whose DB work is rolled back; set `api.active_orders` per test."""
    counter = FakeCounter(active=0)
    app.dependency_overrides[get_db] = lambda: session
    app.dependency_overrides[get_active_order_counter] = lambda: counter
    with TestClient(app) as client:
        client.counter = counter
        yield client
    app.dependency_overrides.clear()


def create(api, name="Ali", phone="+994501112233"):
    return api.post("/couriers", json={"name": name, "phone": phone})


def test_post_couriers_creates_an_active_courier(api) -> None:
    res = create(api, name="  Ali  ")

    assert res.status_code == 201
    body = res.json()
    assert body["name"] == "Ali"
    assert body["phone"] == "+994501112233"
    assert body["is_active"] is True
    assert set(body) == {"id", "name", "phone", "is_active", "created_at"}


def test_post_couriers_blank_name_returns_422_envelope(api) -> None:
    res = create(api, name="   ")

    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_get_couriers_lists_and_filters(api) -> None:
    active_id = create(api, name="Active").json()["id"]
    inactive_id = create(api, name="Inactive").json()["id"]
    api.patch(f"/couriers/{inactive_id}", json={"is_active": False})

    all_ids = {c["id"] for c in api.get("/couriers").json()}
    active_ids = {c["id"] for c in api.get("/couriers", params={"is_active": "true"}).json()}
    inactive_ids = {c["id"] for c in api.get("/couriers", params={"is_active": "false"}).json()}

    assert {active_id, inactive_id} <= all_ids
    assert active_id in active_ids and inactive_id not in active_ids
    assert inactive_id in inactive_ids and active_id not in inactive_ids


def test_patch_deactivates_a_courier_without_active_orders(api) -> None:
    courier_id = create(api).json()["id"]

    res = api.patch(f"/couriers/{courier_id}", json={"is_active": False})

    assert res.status_code == 200
    assert res.json()["is_active"] is False


def test_patch_with_active_orders_returns_409_envelope(api) -> None:
    courier_id = create(api).json()["id"]
    api.counter.active = 3

    res = api.patch(f"/couriers/{courier_id}", json={"is_active": False})

    assert res.status_code == 409
    error = res.json()["error"]
    assert error["code"] == "COURIER_HAS_ACTIVE_ORDERS"
    assert error["details"] == {"active_orders": 3}


def test_patch_unknown_courier_returns_404_envelope(api) -> None:
    res = api.patch(f"/couriers/{uuid4()}", json={"is_active": False})

    assert res.status_code == 404
    assert res.json()["error"]["code"] == "COURIER_NOT_FOUND"


@pytest.fixture
def api_real_counter(session):
    """TestClient with only get_db overridden: PATCH uses the real OrdersRepository counter."""
    app.dependency_overrides[get_db] = lambda: session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_patch_uses_the_real_active_order_counter(api_real_counter, insert_order) -> None:
    courier_id = create(api_real_counter).json()["id"]
    insert_order(status="FAILED", courier_id=UUID(courier_id), delivery_attempts=1)

    res = api_real_counter.patch(f"/couriers/{courier_id}", json={"is_active": False})

    assert res.status_code == 409
    assert res.json()["error"]["details"] == {"active_orders": 1}


def test_patch_deactivates_with_the_real_counter_when_no_active_orders(
    api_real_counter, insert_order
) -> None:
    courier_id = create(api_real_counter).json()["id"]
    insert_order(status="DELIVERED", courier_id=UUID(courier_id))

    res = api_real_counter.patch(f"/couriers/{courier_id}", json={"is_active": False})

    assert res.status_code == 200
    assert res.json()["is_active"] is False


def test_patch_without_is_active_returns_422(api) -> None:
    courier_id = create(api).json()["id"]

    res = api.patch(f"/couriers/{courier_id}", json={})

    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"

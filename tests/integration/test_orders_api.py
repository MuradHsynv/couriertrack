"""HTTP tests for POST /orders, GET /orders/{id} and GET /orders (R2-S5).

Uses the root `client` fixture: real app and PostgreSQL, work rolled back.
"""

from uuid import UUID, uuid4

import pytest

from couriertrack.tracking.history import HistoryRepository

BODY = {"recipient_name": "Ali", "pickup_address": "Baku 1", "dropoff_address": "Baku 2"}
ORDER_FIELDS = {
    "id",
    "reference",
    "recipient_name",
    "pickup_address",
    "dropoff_address",
    "status",
    "courier_id",
    "delivery_attempts",
    "version",
    "created_at",
    "updated_at",
}


def test_post_orders_creates_a_created_order(client) -> None:
    res = client.post("/orders", json={**BODY, "recipient_name": "  Ali  "})

    assert res.status_code == 201
    data = res.json()
    assert set(data) == ORDER_FIELDS
    assert data["status"] == "CREATED"
    assert data["reference"].startswith("CT-")
    assert data["recipient_name"] == "Ali"


def test_post_orders_records_the_actor_header_in_history(client, session) -> None:
    res = client.post("/orders", json=BODY, headers={"X-Actor": "dispatcher:ayaz"})

    events = HistoryRepository(session).list_by_order(UUID(res.json()["id"]))
    assert [(e.from_status, e.to_status, e.actor) for e in events] == [
        (None, "CREATED", "dispatcher:ayaz")
    ]


def test_post_orders_defaults_the_actor_to_system(client, session) -> None:
    res = client.post("/orders", json=BODY)

    events = HistoryRepository(session).list_by_order(UUID(res.json()["id"]))
    assert events[0].actor == "system"


@pytest.mark.parametrize("field", list(BODY))
def test_post_orders_blank_field_returns_422_envelope(client, field) -> None:
    res = client.post("/orders", json={**BODY, field: "   "})

    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_get_order_by_id_returns_internal_details(client) -> None:
    created = client.post("/orders", json=BODY).json()

    res = client.get(f"/orders/{created['id']}")

    assert res.status_code == 200
    assert res.json() == created


def test_get_order_unknown_id_returns_404_envelope(client) -> None:
    res = client.get(f"/orders/{uuid4()}")

    assert res.status_code == 404
    assert res.json()["error"]["code"] == "ORDER_NOT_FOUND"


def test_get_order_invalid_id_returns_422(client) -> None:
    assert client.get("/orders/not-a-uuid").status_code == 422


def test_list_orders_filters_by_status_and_courier(client, insert_order, insert_courier) -> None:
    courier_id = insert_courier()
    assigned = insert_order(status="ASSIGNED", courier_id=courier_id)
    created = client.post("/orders", json=BODY).json()["id"]

    by_status = {o["id"] for o in client.get("/orders", params={"status": "ASSIGNED"}).json()}
    by_courier = {
        o["id"] for o in client.get("/orders", params={"courier_id": str(courier_id)}).json()
    }

    assert str(assigned) in by_status and created not in by_status
    assert by_courier == {str(assigned)}


@pytest.mark.parametrize(
    "params",
    [{"status": "GARBAGE"}, {"limit": 0}, {"limit": 101}, {"offset": -1}, {"courier_id": "x"}],
)
def test_list_orders_rejects_bad_filters_with_422(client, params) -> None:
    res = client.get("/orders", params=params)

    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"

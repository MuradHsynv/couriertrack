"""Pure unit tests for tracking HTTP endpoints (assign, status, history).

Playbook sections 6.4 and 9.3 (owner: Royal, R3).
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from couriertrack.main import create_app
from couriertrack.orders.ports import OrderDTO
from couriertrack.shared.dependencies import (
    get_history_port,
    get_orders_port,
    get_status_engine,
)
from couriertrack.shared.errors import (
    CourierAtCapacity,
    DomainValidationError,
    InvalidTransition,
    VersionConflict,
)
from couriertrack.tracking.ports import HistoryEventDTO


def _make_order(
    *,
    order_id: UUID | None = None,
    status: str = "ASSIGNED",
    courier_id: UUID | None = None,
    version: int = 1,
) -> OrderDTO:
    now = datetime.now(UTC)
    return OrderDTO(
        id=order_id or uuid4(),
        reference="CT-XYZ789",
        recipient_name="Ali",
        pickup_address="Baku 1",
        dropoff_address="Baku 2",
        status=status,
        courier_id=courier_id,
        delivery_attempts=0,
        version=version,
        created_at=now,
        updated_at=now,
    )


class FakeEngine:
    def __init__(self, result: OrderDTO | None = None, error: Exception | None = None) -> None:
        self._result = result
        self._error = error
        self.calls: list[dict[str, Any]] = []

    def change_status(
        self,
        order_id: UUID,
        to_status: str,
        actor: str,
        note: str | None = None,
        expected_version: int | None = None,
        courier_id: UUID | None = None,
    ) -> OrderDTO:
        self.calls.append(
            {
                "order_id": order_id,
                "to_status": to_status,
                "actor": actor,
                "note": note,
                "expected_version": expected_version,
                "courier_id": courier_id,
            }
        )
        if self._error is not None:
            raise self._error
        assert self._result is not None
        return self._result


class FakeOrdersPort:
    def __init__(self, order: OrderDTO | None) -> None:
        self._order = order

    def get(self, order_id: UUID) -> OrderDTO | None:
        if self._order is not None and self._order.id == order_id:
            return self._order
        return None

    def get_by_reference(self, reference: str) -> OrderDTO | None:
        return None

    def update_if_version(
        self, order_id: UUID, expected_version: int, changes: dict[str, Any]
    ) -> int:
        return 0


class FakeHistoryPort:
    def __init__(self, events: list[HistoryEventDTO]) -> None:
        self._events = events

    def append(
        self,
        order_id: UUID,
        from_status: str | None,
        to_status: str,
        actor: str,
        note: str | None = None,
    ) -> None:
        pass

    def list_by_order(self, order_id: UUID) -> list[HistoryEventDTO]:
        return [e for e in self._events if e.order_id == order_id]


def _build_client(
    *,
    engine: FakeEngine | None = None,
    order: OrderDTO | None = None,
    events: list[HistoryEventDTO] | None = None,
) -> TestClient:
    app = create_app()
    if engine is not None:
        app.dependency_overrides[get_status_engine] = lambda: engine
    app.dependency_overrides[get_orders_port] = lambda: FakeOrdersPort(order)
    app.dependency_overrides[get_history_port] = lambda: FakeHistoryPort(events or [])
    return TestClient(app)


def test_assign_endpoint_delegates_to_engine_with_actor() -> None:
    order_id = uuid4()
    courier_id = uuid4()
    expected = _make_order(order_id=order_id, status="ASSIGNED", courier_id=courier_id, version=1)
    engine = FakeEngine(result=expected)
    client = _build_client(engine=engine)

    res = client.post(
        f"/orders/{order_id}/assign",
        json={"courier_id": str(courier_id), "note": "rush", "expected_version": 0},
        headers={"X-Actor": "dispatcher:royal"},
    )

    assert res.status_code == 200
    assert "X-Request-ID" in res.headers
    body = res.json()
    assert body["id"] == str(order_id)
    assert body["status"] == "ASSIGNED"
    assert body["courier_id"] == str(courier_id)
    assert engine.calls == [
        {
            "order_id": order_id,
            "to_status": "ASSIGNED",
            "actor": "dispatcher:royal",
            "note": "rush",
            "expected_version": 0,
            "courier_id": courier_id,
        }
    ]


def test_assign_endpoint_defaults_actor_to_system_and_propagates_409() -> None:
    order_id = uuid4()
    courier_id = uuid4()
    engine = FakeEngine(error=CourierAtCapacity(str(courier_id), 5))
    client = _build_client(engine=engine)

    res = client.post(
        f"/orders/{order_id}/assign",
        json={"courier_id": str(courier_id)},
    )

    assert res.status_code == 409
    assert res.json()["error"]["code"] == "COURIER_AT_CAPACITY"
    assert engine.calls[0]["actor"] == "system"


def test_status_endpoint_delegates_and_returns_updated_order() -> None:
    order_id = uuid4()
    expected = _make_order(order_id=order_id, status="PICKED_UP", version=2)
    engine = FakeEngine(result=expected)
    client = _build_client(engine=engine)

    res = client.post(
        f"/orders/{order_id}/status",
        json={"to_status": "PICKED_UP", "note": "picked up", "expected_version": 1},
        headers={"X-Actor": "courier:1"},
    )

    assert res.status_code == 200
    assert res.json()["status"] == "PICKED_UP"
    assert res.json()["version"] == 2
    assert engine.calls == [
        {
            "order_id": order_id,
            "to_status": "PICKED_UP",
            "actor": "courier:1",
            "note": "picked up",
            "expected_version": 1,
            "courier_id": None,
        }
    ]


def test_status_endpoint_returns_uniform_error_envelopes() -> None:
    order_id = uuid4()

    res_409 = _build_client(
        engine=FakeEngine(error=InvalidTransition("DELIVERED", "IN_TRANSIT"))
    ).post(
        f"/orders/{order_id}/status",
        json={"to_status": "IN_TRANSIT"},
    )
    assert res_409.status_code == 409
    assert res_409.json()["error"]["code"] == "INVALID_TRANSITION"

    res_ver = _build_client(engine=FakeEngine(error=VersionConflict(str(order_id)))).post(
        f"/orders/{order_id}/status",
        json={"to_status": "DELIVERED", "expected_version": 0},
    )
    assert res_ver.status_code == 409
    assert res_ver.json()["error"]["code"] == "VERSION_CONFLICT"

    res_422 = _build_client(engine=FakeEngine(error=DomainValidationError("bad status"))).post(
        f"/orders/{order_id}/status",
        json={"to_status": "GARBAGE"},
    )
    assert res_422.status_code == 422
    assert res_422.json()["error"]["code"] == "VALIDATION_ERROR"


def test_history_endpoint_returns_ordered_events() -> None:
    order = _make_order(status="PICKED_UP", version=2)
    now = datetime.now(UTC)
    events = [
        HistoryEventDTO(
            id=1,
            order_id=order.id,
            from_status=None,
            to_status="CREATED",
            actor="system",
            note="order created",
            created_at=now,
        ),
        HistoryEventDTO(
            id=2,
            order_id=order.id,
            from_status="CREATED",
            to_status="ASSIGNED",
            actor="dispatcher:1",
            note=None,
            created_at=now,
        ),
    ]
    client = _build_client(order=order, events=events)

    res = client.get(f"/orders/{order.id}/history")

    assert res.status_code == 200
    data = res.json()
    assert len(data) == 2
    assert [e["id"] for e in data] == [1, 2]
    assert data[0]["from_status"] is None
    assert data[0]["to_status"] == "CREATED"
    assert data[1]["to_status"] == "ASSIGNED"


def test_history_endpoint_returns_404_for_unknown_order() -> None:
    missing_id = uuid4()
    client = _build_client(order=None, events=[])

    res = client.get(f"/orders/{missing_id}/history")

    assert res.status_code == 404
    assert res.json()["error"]["code"] == "ORDER_NOT_FOUND"

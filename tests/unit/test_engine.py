"""Pure unit tests for StatusEngine covering BR-1 through BR-10 and rollbacks.

Playbook sections 3.3 and 9.3 (owner: Royal, R3).
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest

from couriertrack.couriers.ports import CourierDTO
from couriertrack.orders.ports import OrderDTO
from couriertrack.shared.config import settings
from couriertrack.shared.errors import (
    CourierAtCapacity,
    CourierInactive,
    CourierNotFound,
    DomainValidationError,
    InvalidTransition,
    MaxAttemptsReached,
    OrderNotFound,
    VersionConflict,
)
from couriertrack.tracking.engine import StatusEngine
from couriertrack.tracking.ports import HistoryEventDTO


def _make_order(
    *,
    order_id: UUID | None = None,
    status: str = "CREATED",
    courier_id: UUID | None = None,
    delivery_attempts: int = 0,
    version: int = 0,
) -> OrderDTO:
    now = datetime.now(UTC)
    return OrderDTO(
        id=order_id or uuid4(),
        reference="CT-ABC123",
        recipient_name="Ali",
        pickup_address="Baku 1",
        dropoff_address="Baku 2",
        status=status,
        courier_id=courier_id,
        delivery_attempts=delivery_attempts,
        version=version,
        created_at=now,
        updated_at=now,
    )


def _make_courier(*, courier_id: UUID | None = None, is_active: bool = True) -> CourierDTO:
    return CourierDTO(
        id=courier_id or uuid4(),
        name="Murad",
        phone="+994501112233",
        is_active=is_active,
        created_at=datetime.now(UTC),
    )


class FakeSession:
    def __init__(self, *, fail_on_commit: bool = False) -> None:
        self.commits = 0
        self.rollbacks = 0
        self._fail_on_commit = fail_on_commit

    def commit(self) -> None:
        if self._fail_on_commit:
            raise RuntimeError("db commit failed")
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


class FakeOrdersPort:
    def __init__(
        self,
        order: OrderDTO | None,
        *,
        rowcount_override: int | None = None,
        vanish_after_update: bool = False,
    ) -> None:
        self._order = order
        self._rowcount_override = rowcount_override
        self._vanish_after_update = vanish_after_update
        self.last_changes: dict[str, Any] | None = None

    def get(self, order_id: UUID) -> OrderDTO | None:
        if self._order is not None and self._order.id == order_id:
            return self._order
        return None

    def get_by_reference(self, reference: str) -> OrderDTO | None:
        if self._order is not None and self._order.reference == reference:
            return self._order
        return None

    def update_if_version(
        self, order_id: UUID, expected_version: int, changes: dict[str, Any]
    ) -> int:
        self.last_changes = dict(changes)
        if self._rowcount_override is not None:
            return self._rowcount_override
        if self._order is None or self._order.id != order_id:
            return 0
        if self._order.version != expected_version:
            return 0
        if self._vanish_after_update:
            self._order = None
            return 1
        self._order = OrderDTO(
            id=self._order.id,
            reference=self._order.reference,
            recipient_name=self._order.recipient_name,
            pickup_address=self._order.pickup_address,
            dropoff_address=self._order.dropoff_address,
            status=changes.get("status", self._order.status),
            courier_id=changes["courier_id"] if "courier_id" in changes else self._order.courier_id,
            delivery_attempts=changes.get("delivery_attempts", self._order.delivery_attempts),
            version=self._order.version + 1,
            created_at=self._order.created_at,
            updated_at=datetime.now(UTC),
        )
        return 1


class FakeCouriersPort:
    def __init__(self, courier: CourierDTO | None = None) -> None:
        self._courier = courier
        self.locked_ids: list[UUID] = []

    def get_for_update(self, courier_id: UUID) -> CourierDTO | None:
        self.locked_ids.append(courier_id)
        if self._courier is not None and self._courier.id == courier_id:
            return self._courier
        return None


class FakeActiveCounter:
    def __init__(self, count: int = 0) -> None:
        self._count = count

    def count_active_orders(self, courier_id: UUID) -> int:
        return self._count


class FakeHistoryPort:
    def __init__(self) -> None:
        self.events: list[HistoryEventDTO] = []

    def append(
        self,
        order_id: UUID,
        from_status: str | None,
        to_status: str,
        actor: str,
        note: str | None = None,
    ) -> None:
        self.events.append(
            HistoryEventDTO(
                id=len(self.events) + 1,
                order_id=order_id,
                from_status=from_status,
                to_status=to_status,
                actor=actor,
                note=note,
                created_at=datetime.now(UTC),
            )
        )

    def list_by_order(self, order_id: UUID) -> list[HistoryEventDTO]:
        return [e for e in self.events if e.order_id == order_id]


def _build_engine(
    *,
    order: OrderDTO | None = None,
    courier: CourierDTO | None = None,
    active_count: int = 0,
    rowcount_override: int | None = None,
    vanish_after_update: bool = False,
    fail_on_commit: bool = False,
) -> tuple[StatusEngine, FakeSession, FakeOrdersPort, FakeCouriersPort, FakeHistoryPort]:
    session = FakeSession(fail_on_commit=fail_on_commit)
    orders_port = FakeOrdersPort(
        order,
        rowcount_override=rowcount_override,
        vanish_after_update=vanish_after_update,
    )
    couriers_port = FakeCouriersPort(courier)
    active_counter = FakeActiveCounter(active_count)
    history_port = FakeHistoryPort()
    engine = StatusEngine(
        session=session,  # type: ignore[arg-type]
        orders_port=orders_port,
        couriers_port=couriers_port,
        active_counter=active_counter,
        history_port=history_port,
    )
    return engine, session, orders_port, couriers_port, history_port


def test_invalid_to_status_raises_422_and_rolls_back() -> None:
    order = _make_order()
    engine, session, _, _, history = _build_engine(order=order)

    with pytest.raises(DomainValidationError) as exc_info:
        engine.change_status(order.id, "GARBAGE", actor="dispatcher")

    assert exc_info.value.status_code == 422
    assert session.rollbacks == 1
    assert session.commits == 0
    assert history.events == []


def test_note_over_500_chars_raises_422_and_rolls_back() -> None:
    order = _make_order()
    engine, session, _, _, history = _build_engine(order=order)

    with pytest.raises(DomainValidationError) as exc_info:
        engine.change_status(order.id, "CANCELLED", actor="dispatcher", note="x" * 501)

    assert exc_info.value.status_code == 422
    assert session.rollbacks == 1
    assert history.events == []


def test_missing_order_raises_404_and_rolls_back() -> None:
    engine, session, _, _, _ = _build_engine(order=None)

    with pytest.raises(OrderNotFound) as exc_info:
        engine.change_status(uuid4(), "CANCELLED", actor="dispatcher")

    assert exc_info.value.status_code == 404
    assert session.rollbacks == 1


def test_expected_version_mismatch_raises_409() -> None:
    order = _make_order(status="CREATED", version=2)
    engine, session, _, _, history = _build_engine(order=order)

    with pytest.raises(VersionConflict) as exc_info:
        engine.change_status(order.id, "CANCELLED", actor="dispatcher", expected_version=1)

    assert exc_info.value.status_code == 409
    assert session.rollbacks == 1
    assert history.events == []


@pytest.mark.parametrize(
    ("from_status", "to_status"),
    [
        ("DELIVERED", "IN_TRANSIT"),
        ("CANCELLED", "CREATED"),
        ("PICKED_UP", "CANCELLED"),
        ("CREATED", "DELIVERED"),
    ],
)
def test_forbidden_transition_raises_409_without_history(from_status: str, to_status: str) -> None:
    order = _make_order(status=from_status)
    engine, session, _, _, history = _build_engine(order=order)

    with pytest.raises(InvalidTransition) as exc_info:
        engine.change_status(order.id, to_status, actor="dispatcher")

    assert exc_info.value.status_code == 409
    assert session.rollbacks == 1
    assert session.commits == 0
    assert history.events == []


def test_assign_requires_courier_id() -> None:
    order = _make_order(status="CREATED")
    engine, session, _, _, _ = _build_engine(order=order)

    with pytest.raises(DomainValidationError) as exc_info:
        engine.change_status(order.id, "ASSIGNED", actor="dispatcher", courier_id=None)

    assert exc_info.value.status_code == 422
    assert session.rollbacks == 1


def test_assign_missing_courier_raises_404() -> None:
    order = _make_order(status="CREATED")
    engine, session, _, _, _ = _build_engine(order=order, courier=None)

    with pytest.raises(CourierNotFound) as exc_info:
        engine.change_status(order.id, "ASSIGNED", actor="dispatcher", courier_id=uuid4())

    assert exc_info.value.status_code == 404
    assert session.rollbacks == 1


def test_assign_inactive_courier_raises_409() -> None:
    order = _make_order(status="CREATED")
    courier = _make_courier(is_active=False)
    engine, session, _, _, _ = _build_engine(order=order, courier=courier)

    with pytest.raises(CourierInactive) as exc_info:
        engine.change_status(order.id, "ASSIGNED", actor="dispatcher", courier_id=courier.id)

    assert exc_info.value.status_code == 409
    assert session.rollbacks == 1


def test_assign_at_capacity_raises_409() -> None:
    order = _make_order(status="CREATED")
    courier = _make_courier(is_active=True)
    engine, session, _, couriers_port, history = _build_engine(
        order=order,
        courier=courier,
        active_count=settings.MAX_ACTIVE_ORDERS,
    )

    with pytest.raises(CourierAtCapacity) as exc_info:
        engine.change_status(order.id, "ASSIGNED", actor="dispatcher", courier_id=courier.id)

    assert exc_info.value.status_code == 409
    assert couriers_port.locked_ids == [courier.id]
    assert session.rollbacks == 1
    assert history.events == []


def test_assign_succeeds_and_commits_with_history() -> None:
    order = _make_order(status="CREATED", version=0)
    courier = _make_courier(is_active=True)
    engine, session, _, couriers_port, history = _build_engine(
        order=order,
        courier=courier,
        active_count=settings.MAX_ACTIVE_ORDERS - 1,
    )

    updated = engine.change_status(
        order.id,
        "ASSIGNED",
        actor="dispatcher-1",
        note="assigned to courier",
        expected_version=0,
        courier_id=courier.id,
    )

    assert updated.status == "ASSIGNED"
    assert updated.courier_id == courier.id
    assert updated.version == 1
    assert couriers_port.locked_ids == [courier.id]
    assert session.commits == 1
    assert session.rollbacks == 0
    assert len(history.events) == 1
    assert history.events[0].from_status == "CREATED"
    assert history.events[0].to_status == "ASSIGNED"
    assert history.events[0].actor == "dispatcher-1"
    assert history.events[0].note == "assigned to courier"


@pytest.mark.parametrize(
    ("from_status", "to_status"),
    [
        ("ASSIGNED", "CREATED"),
        ("ASSIGNED", "CANCELLED"),
        ("FAILED", "CANCELLED"),
    ],
)
def test_unassign_and_cancel_clear_courier_id(from_status: str, to_status: str) -> None:
    order = _make_order(status=from_status, courier_id=uuid4(), version=1)
    engine, session, _, _, history = _build_engine(order=order)

    updated = engine.change_status(order.id, to_status, actor="dispatcher")

    assert updated.status == to_status
    assert updated.courier_id is None
    assert session.commits == 1
    assert len(history.events) == 1


def test_failed_transition_increments_delivery_attempts() -> None:
    courier_id = uuid4()
    order = _make_order(status="IN_TRANSIT", courier_id=courier_id, delivery_attempts=1, version=3)
    engine, session, _, _, history = _build_engine(order=order)

    updated = engine.change_status(order.id, "FAILED", actor="courier-1", note="recipient away")

    assert updated.status == "FAILED"
    assert updated.courier_id == courier_id
    assert updated.delivery_attempts == 2
    assert updated.version == 4
    assert session.commits == 1
    assert len(history.events) == 1


def test_retry_from_failed_allowed_below_max_attempts() -> None:
    order = _make_order(
        status="FAILED",
        courier_id=uuid4(),
        delivery_attempts=settings.MAX_ATTEMPTS - 1,
    )
    engine, session, _, _, _ = _build_engine(order=order)

    updated = engine.change_status(order.id, "IN_TRANSIT", actor="courier-1")

    assert updated.status == "IN_TRANSIT"
    assert session.commits == 1


def test_retry_from_failed_blocked_at_max_attempts() -> None:
    order = _make_order(
        status="FAILED",
        courier_id=uuid4(),
        delivery_attempts=settings.MAX_ATTEMPTS,
    )
    engine, session, _, _, history = _build_engine(order=order)

    with pytest.raises(MaxAttemptsReached) as exc_info:
        engine.change_status(order.id, "IN_TRANSIT", actor="courier-1")

    assert exc_info.value.status_code == 409
    assert session.rollbacks == 1
    assert history.events == []


def test_optimistic_lock_zero_rows_updated_raises_409() -> None:
    order = _make_order(status="IN_TRANSIT", courier_id=uuid4(), version=2)
    engine, session, _, _, history = _build_engine(order=order, rowcount_override=0)

    with pytest.raises(VersionConflict) as exc_info:
        engine.change_status(order.id, "DELIVERED", actor="courier-1")

    assert exc_info.value.status_code == 409
    assert session.rollbacks == 1
    assert session.commits == 0
    assert history.events == []


def test_missing_order_after_commit_raises_404() -> None:
    order = _make_order(status="IN_TRANSIT", courier_id=uuid4())
    engine, session, _, _, _ = _build_engine(order=order, vanish_after_update=True)

    with pytest.raises(OrderNotFound):
        engine.change_status(order.id, "DELIVERED", actor="courier-1")

    assert session.rollbacks == 1


def test_unexpected_exception_rolls_back_session() -> None:
    order = _make_order(status="IN_TRANSIT", courier_id=uuid4())
    engine, session, _, _, _ = _build_engine(order=order, fail_on_commit=True)

    with pytest.raises(RuntimeError, match="db commit failed"):
        engine.change_status(order.id, "DELIVERED", actor="courier-1")

    assert session.rollbacks == 1


class FakeOrdersWithCounter(FakeOrdersPort):
    def count_active_orders(self, courier_id: UUID) -> int:
        return 0


def test_init_accepts_short_keyword_aliases_and_defaults_active_counter() -> None:
    order = _make_order(status="CREATED")
    courier = _make_courier(is_active=True)
    session = FakeSession()
    orders_repo = FakeOrdersWithCounter(order)
    couriers_repo = FakeCouriersPort(courier)
    history_repo = FakeHistoryPort()

    engine = StatusEngine(
        session=session,  # type: ignore[arg-type]
        orders=orders_repo,
        couriers=couriers_repo,
        history=history_repo,
    )
    updated = engine.change_status(order.id, "ASSIGNED", actor="dispatcher", courier_id=courier.id)

    assert updated.status == "ASSIGNED"
    assert updated.courier_id == courier.id


def test_init_raises_type_error_when_required_ports_missing() -> None:
    with pytest.raises(TypeError):
        StatusEngine(session=FakeSession())  # type: ignore[arg-type]

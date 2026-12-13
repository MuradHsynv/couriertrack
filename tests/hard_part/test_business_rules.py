"""Adversarial business-rule verification against PostgreSQL (BR-1 through BR-10, GS-03..GS-15)."""

from collections.abc import Callable
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from couriertrack.couriers.repository import CouriersRepository
from couriertrack.couriers.service import CourierService
from couriertrack.orders.repository import OrdersRepository
from couriertrack.shared.config import settings
from couriertrack.shared.errors import (
    CourierAtCapacity,
    CourierHasActiveOrders,
    CourierInactive,
    CourierNotFound,
    DomainValidationError,
    InvalidTransition,
    MaxAttemptsReached,
    OrderNotFound,
)
from couriertrack.tracking.history import HistoryRepository
from couriertrack.tracking.transitions import OrderStatus

tracking_engine_mod = pytest.importorskip(
    "couriertrack.tracking.engine",
    reason="Waiting for Royal's tracking/engine.py PR to merge",
)
StatusEngine = tracking_engine_mod.StatusEngine


@pytest.fixture
def wiring(
    session: Session,
) -> tuple[CouriersRepository, OrdersRepository, HistoryRepository, object]:
    couriers_repo = CouriersRepository(session)
    orders_repo = OrdersRepository(session)
    history_repo = HistoryRepository(session)
    engine = StatusEngine(
        session=session,
        orders_port=orders_repo,
        couriers_port=couriers_repo,
        active_counter=orders_repo,
        history_port=history_repo,
    )
    return couriers_repo, orders_repo, history_repo, engine


def _seed_order(
    session: Session,
    insert_order: Callable[..., UUID],
    history_repo: HistoryRepository,
    ref: str,
) -> UUID:
    order_id = insert_order(reference=ref)
    history_repo.append(
        order_id=order_id,
        from_status=None,
        to_status=OrderStatus.CREATED.value,
        actor="system",
    )
    session.commit()
    return order_id


def test_delivered_is_terminal(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-03 (BR-2, BR-3): Delivered order cannot return to transit or any other status."""
    _, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Courier A", phone="+994501110001")
    order_id = _seed_order(session, insert_order, history_repo, "CT-BR02-DEL")

    engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
    engine.change_status(order_id, OrderStatus.PICKED_UP.value, actor="courier")
    engine.change_status(order_id, OrderStatus.IN_TRANSIT.value, actor="courier")
    delivered = engine.change_status(order_id, OrderStatus.DELIVERED.value, actor="courier")
    history_before = history_repo.list_by_order(order_id)

    for target in OrderStatus:
        with pytest.raises(InvalidTransition):
            engine.change_status(order_id, target.value, actor="disp")

    assert orders_repo.get(order_id).status == OrderStatus.DELIVERED.value
    assert orders_repo.get(order_id).version == delivered.version
    assert history_repo.list_by_order(order_id) == history_before


def test_cancelled_is_terminal(
    session: Session,
    wiring: tuple,
    insert_order: Callable[..., UUID],
) -> None:
    """GS-04 (BR-2): Cancelled order has no outgoing transitions."""
    _, orders_repo, history_repo, engine = wiring
    order_id = _seed_order(session, insert_order, history_repo, "CT-BR02-CAN")

    cancelled = engine.change_status(order_id, OrderStatus.CANCELLED.value, actor="disp")
    history_before = history_repo.list_by_order(order_id)

    for target in OrderStatus:
        with pytest.raises(InvalidTransition):
            engine.change_status(order_id, target.value, actor="disp")

    assert orders_repo.get(order_id).version == cancelled.version
    assert history_repo.list_by_order(order_id) == history_before


def test_no_cancel_after_pickup(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-05 (BR-4): Cancellation after pickup (PICKED_UP or IN_TRANSIT) is rejected."""
    _, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Courier B", phone="+994501110002")
    order_id = _seed_order(session, insert_order, history_repo, "CT-BR04-NOPICK")

    engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
    engine.change_status(order_id, OrderStatus.PICKED_UP.value, actor="courier")
    history_at_pickup = history_repo.list_by_order(order_id)

    with pytest.raises(InvalidTransition):
        engine.change_status(order_id, OrderStatus.CANCELLED.value, actor="disp")
    assert history_repo.list_by_order(order_id) == history_at_pickup

    engine.change_status(order_id, OrderStatus.IN_TRANSIT.value, actor="courier")
    history_in_transit = history_repo.list_by_order(order_id)

    with pytest.raises(InvalidTransition):
        engine.change_status(order_id, OrderStatus.CANCELLED.value, actor="disp")
    assert history_repo.list_by_order(order_id) == history_in_transit


def test_cancel_frees_capacity(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-06 (BR-4, BR-10): Cancellation from ASSIGNED or FAILED clears courier and frees slot."""
    _, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Courier C", phone="+994501110003")

    # 1. Cancel from ASSIGNED
    order_1 = _seed_order(session, insert_order, history_repo, "CT-BR04-FREE1")
    engine.change_status(order_1, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
    assert orders_repo.count_active_orders(courier_id) == 1

    cancelled_1 = engine.change_status(order_1, OrderStatus.CANCELLED.value, actor="disp")
    assert cancelled_1.courier_id is None
    assert orders_repo.count_active_orders(courier_id) == 0

    # 2. Cancel from FAILED also releases courier capacity
    order_2 = _seed_order(session, insert_order, history_repo, "CT-BR04-FREE2")
    engine.change_status(order_2, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
    engine.change_status(order_2, OrderStatus.PICKED_UP.value, actor="courier")
    engine.change_status(order_2, OrderStatus.IN_TRANSIT.value, actor="courier")
    engine.change_status(order_2, OrderStatus.FAILED.value, actor="courier")
    assert orders_repo.count_active_orders(courier_id) == 1

    cancelled_2 = engine.change_status(order_2, OrderStatus.CANCELLED.value, actor="disp")
    assert cancelled_2.courier_id is None
    assert orders_repo.count_active_orders(courier_id) == 0


def test_capacity_limit(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-07 (BR-5): Max 5 active orders (including FAILED); 6th assignment fails with 409."""
    _, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Courier Cap", phone="+994501110004")

    for idx in range(settings.MAX_ACTIVE_ORDERS):
        oid = _seed_order(session, insert_order, history_repo, f"CT-CAP-{idx}")
        engine.change_status(oid, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
        if idx == 0:
            # FAILED still counts toward active courier capacity (BR-5).
            engine.change_status(oid, OrderStatus.PICKED_UP.value, actor="courier")
            engine.change_status(oid, OrderStatus.IN_TRANSIT.value, actor="courier")
            engine.change_status(oid, OrderStatus.FAILED.value, actor="courier")

    assert orders_repo.count_active_orders(courier_id) == settings.MAX_ACTIVE_ORDERS

    sixth_id = _seed_order(session, insert_order, history_repo, "CT-CAP-6TH")
    with pytest.raises(CourierAtCapacity) as exc_info:
        engine.change_status(
            sixth_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id
        )

    assert exc_info.value.status_code == 409
    assert orders_repo.get(sixth_id).status == OrderStatus.CREATED.value
    assert orders_repo.get(sixth_id).courier_id is None


def test_inactive_courier(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-08 (BR-5): Assignment to an inactive courier is rejected with COURIER_INACTIVE."""
    _, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Inactive Courier", phone="+994501110005", is_active=False)
    session.commit()

    order_id = _seed_order(session, insert_order, history_repo, "CT-INACT-1")
    with pytest.raises(CourierInactive) as exc_info:
        engine.change_status(
            order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id
        )

    assert exc_info.value.status_code == 409
    assert orders_repo.get(order_id).status == OrderStatus.CREATED.value
    assert orders_repo.get(order_id).courier_id is None


def test_assign_validation_and_reassignment_guard(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """BR-10: Assigning requires a valid courier_id; direct reassignment without unassign fails."""
    _, orders_repo, history_repo, engine = wiring
    courier_a = insert_courier(name="Courier One", phone="+994501110011")
    courier_b = insert_courier(name="Courier Two", phone="+994501110012")
    order_id = _seed_order(session, insert_order, history_repo, "CT-REASSIGN-1")

    with pytest.raises(DomainValidationError):
        engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=None)

    with pytest.raises(CourierNotFound):
        engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=uuid4())

    engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_a)

    # Direct ASSIGNED -> ASSIGNED to another courier must be rejected; must unassign first.
    with pytest.raises(InvalidTransition):
        engine.change_status(
            order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_b
        )

    assert orders_repo.get(order_id).courier_id == courier_a


def test_deactivate_blocked_with_active_orders(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-09 (BR-6): Courier with active orders cannot be deactivated."""
    couriers_repo, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Busy Courier", phone="+994501110006")
    order_id = _seed_order(session, insert_order, history_repo, "CT-DEACT-1")
    engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)

    courier_service = CourierService(session, couriers_repo)
    with pytest.raises(CourierHasActiveOrders) as exc_info:
        courier_service.set_active(courier_id, is_active=False, active_counter=orders_repo)

    assert exc_info.value.status_code == 409
    assert couriers_repo.get(courier_id).is_active is True


def test_history_complete_and_ordered(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-10 (BR-7): History is complete and chronological; rejected transitions append 0 rows."""
    _, _, history_repo, engine = wiring
    courier_id = insert_courier(name="History Courier", phone="+994501110007")
    order_id = _seed_order(session, insert_order, history_repo, "CT-HIST-1")

    engine.change_status(
        order_id, OrderStatus.ASSIGNED.value, actor="disp:1", courier_id=courier_id
    )
    with pytest.raises(InvalidTransition):
        engine.change_status(order_id, OrderStatus.DELIVERED.value, actor="disp:1")
    engine.change_status(order_id, OrderStatus.PICKED_UP.value, actor="courier:1")

    events = history_repo.list_by_order(order_id)
    assert [(e.from_status, e.to_status, e.actor) for e in events] == [
        (None, "CREATED", "system"),
        ("CREATED", "ASSIGNED", "disp:1"),
        ("ASSIGNED", "PICKED_UP", "courier:1"),
    ]
    assert [e.id for e in events] == sorted(e.id for e in events)


def test_attempts_counter(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-11 (BR-8): Moving from IN_TRANSIT to FAILED increments delivery_attempts by 1."""
    _, _, history_repo, engine = wiring
    courier_id = insert_courier(name="Attempt Courier", phone="+994501110008")
    order_id = _seed_order(session, insert_order, history_repo, "CT-ATT-1")

    engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
    engine.change_status(order_id, OrderStatus.PICKED_UP.value, actor="courier")
    engine.change_status(order_id, OrderStatus.IN_TRANSIT.value, actor="courier")

    failed = engine.change_status(order_id, OrderStatus.FAILED.value, actor="courier")
    assert failed.delivery_attempts == 1
    assert failed.courier_id == courier_id


def test_max_attempts_blocks_retry(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-12 (BR-8): Retries succeed below MAX_ATTEMPTS (3) and return 409 once reached."""
    _, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Max Attempt Courier", phone="+994501110009")
    order_id = _seed_order(session, insert_order, history_repo, "CT-MAXATT-1")

    engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
    engine.change_status(order_id, OrderStatus.PICKED_UP.value, actor="courier")

    for attempt in range(1, settings.MAX_ATTEMPTS + 1):
        retried = engine.change_status(order_id, OrderStatus.IN_TRANSIT.value, actor="courier")
        assert retried.delivery_attempts == attempt - 1
        failed = engine.change_status(order_id, OrderStatus.FAILED.value, actor="courier")
        assert failed.delivery_attempts == attempt

    history_before = history_repo.list_by_order(order_id)
    with pytest.raises(MaxAttemptsReached) as exc_info:
        engine.change_status(order_id, OrderStatus.IN_TRANSIT.value, actor="courier")

    assert exc_info.value.status_code == 409
    assert orders_repo.get(order_id).status == OrderStatus.FAILED.value
    assert history_repo.list_by_order(order_id) == history_before


def test_unassign_clears_courier(
    session: Session,
    wiring: tuple,
    insert_courier: Callable[..., UUID],
    insert_order: Callable[..., UUID],
) -> None:
    """GS-14 (BR-10): Unassigning an ASSIGNED order back to CREATED clears courier_id."""
    _, orders_repo, history_repo, engine = wiring
    courier_id = insert_courier(name="Unassign Courier", phone="+994501110010")
    order_id = _seed_order(session, insert_order, history_repo, "CT-UNASSIGN-1")

    engine.change_status(order_id, OrderStatus.ASSIGNED.value, actor="disp", courier_id=courier_id)
    assert orders_repo.count_active_orders(courier_id) == 1

    unassigned = engine.change_status(order_id, OrderStatus.CREATED.value, actor="disp")
    assert unassigned.status == OrderStatus.CREATED.value
    assert unassigned.courier_id is None
    assert orders_repo.count_active_orders(courier_id) == 0


def test_garbage_status_and_unknown_order_rejected(
    session: Session,
    wiring: tuple,
    insert_order: Callable[..., UUID],
) -> None:
    """GS-15: Unsupported status string and unknown order ID are rejected cleanly."""
    _, orders_repo, history_repo, engine = wiring
    order_id = _seed_order(session, insert_order, history_repo, "CT-GARBAGE-1")
    history_before = history_repo.list_by_order(order_id)

    with pytest.raises((DomainValidationError, InvalidTransition)):
        engine.change_status(order_id, "TELEPORTED", actor="disp")

    with pytest.raises(OrderNotFound):
        engine.change_status(uuid4(), OrderStatus.CANCELLED.value, actor="disp")

    assert orders_repo.get(order_id).status == OrderStatus.CREATED.value
    assert history_repo.list_by_order(order_id) == history_before
    session.execute(text("SELECT 1"))

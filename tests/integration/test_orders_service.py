"""Integration tests for OrderService (R2-S5) against real PostgreSQL.

create_order: CT- reference, retry on reference collision (max 5 tries),
one initial history event None -> CREATED in the same transaction (BR-7).
"""

from uuid import uuid4

import pytest
from sqlalchemy import text

from couriertrack.orders.repository import OrdersRepository
from couriertrack.orders.service import OrderService, ReferenceGenerationError
from couriertrack.shared.errors import OrderNotFound
from couriertrack.tracking.history import HistoryRepository

ADDRESS = {"recipient_name": "Ali", "pickup_address": "Baku 1", "dropoff_address": "Baku 2"}


def make_service(session, references=None) -> OrderService:
    kwargs = {}
    if references is not None:
        sequence = iter(references)
        kwargs["new_reference"] = lambda: next(sequence)
    return OrderService(session, OrdersRepository(session), HistoryRepository(session), **kwargs)


def count_orders(session, reference: str) -> int:
    return session.execute(
        text("SELECT count(*) FROM orders WHERE reference = :r"), {"r": reference}
    ).scalar_one()


def test_create_order_starts_in_created_with_a_ct_reference(session) -> None:
    order = make_service(session).create_order(**ADDRESS, actor="dispatcher:test")

    assert order.status == "CREATED"
    assert order.reference.startswith("CT-") and len(order.reference) == 9
    assert order.courier_id is None
    assert (order.delivery_attempts, order.version) == (0, 0)
    assert OrdersRepository(session).get(order.id) == order


def test_create_order_appends_exactly_one_creation_event(session) -> None:
    order = make_service(session).create_order(**ADDRESS, actor="dispatcher:test")

    events = HistoryRepository(session).list_by_order(order.id)

    assert len(events) == 1
    event = events[0]
    assert (event.from_status, event.to_status) == (None, "CREATED")
    assert (event.actor, event.note) == ("dispatcher:test", "order created")


def test_create_order_retries_when_the_reference_is_taken(session, insert_order) -> None:
    insert_order(reference="CT-AAAAAA")
    service = make_service(session, ["CT-AAAAAA", "CT-AAAAAA", "CT-BBBBBB"])

    order = service.create_order(**ADDRESS, actor="system")

    assert order.reference == "CT-BBBBBB"
    assert count_orders(session, "CT-AAAAAA") == 1
    assert len(HistoryRepository(session).list_by_order(order.id)) == 1


def test_create_order_gives_up_after_five_collisions(session, insert_order) -> None:
    insert_order(reference="CT-AAAAAA")
    calls = []

    def always_taken() -> str:
        calls.append(1)
        return "CT-AAAAAA"

    service = OrderService(
        session, OrdersRepository(session), HistoryRepository(session), new_reference=always_taken
    )

    with pytest.raises(ReferenceGenerationError):
        service.create_order(**ADDRESS, actor="system")

    assert len(calls) == 5
    assert count_orders(session, "CT-AAAAAA") == 1


def test_get_order_returns_the_order(session) -> None:
    service = make_service(session)
    created = service.create_order(**ADDRESS, actor="system")

    assert service.get_order(created.id) == created


def test_get_order_unknown_raises_not_found(session) -> None:
    with pytest.raises(OrderNotFound):
        make_service(session).get_order(uuid4())


def test_list_orders_filters_by_status_and_courier(session, insert_order, insert_courier) -> None:
    courier_id = insert_courier()
    assigned = insert_order(status="ASSIGNED", courier_id=courier_id)
    created = insert_order(status="CREATED")
    service = make_service(session)

    assigned_ids = {o.id for o in service.list_orders(status="ASSIGNED")}
    courier_ids = {o.id for o in service.list_orders(courier_id=courier_id)}

    assert assigned in assigned_ids and created not in assigned_ids
    assert courier_ids == {assigned}


def test_list_orders_paginates_without_overlap(session, insert_order) -> None:
    ids = {insert_order() for _ in range(3)}
    service = make_service(session)

    first = [o.id for o in service.list_orders(limit=2, offset=0)]
    rest = [o.id for o in service.list_orders(limit=50, offset=2)]

    assert len(first) == 2
    assert set(first).isdisjoint(rest)
    assert ids <= set(first) | set(rest)

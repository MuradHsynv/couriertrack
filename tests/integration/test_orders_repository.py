"""Integration tests for OrdersRepository (R2-S4) against real PostgreSQL.

It implements two ports:
- OrdersPort: get, get_by_reference and update_if_version, the optimistic
  version lock behind BR-9 (only the status engine may call it);
- ActiveOrderCounter: count_active_orders, used for capacity (BR-5) and the
  deactivation guard (BR-6). FAILED counts as active.
"""

from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from couriertrack.couriers.ports import ActiveOrderCounter
from couriertrack.orders.ports import OrderDTO, OrdersPort
from couriertrack.orders.repository import OrdersRepository

STATUSES = ["CREATED", "ASSIGNED", "PICKED_UP", "IN_TRANSIT", "DELIVERED", "FAILED", "CANCELLED"]


@pytest.fixture
def repo(session) -> OrdersRepository:
    return OrdersRepository(session)


def test_repository_satisfies_both_ports(repo) -> None:
    orders_port: OrdersPort = repo
    counter: ActiveOrderCounter = repo

    assert callable(orders_port.update_if_version)
    assert callable(counter.count_active_orders)


# ------------------------------------------------------------------ reads


def test_get_returns_an_order_dto_with_defaults(repo, insert_order) -> None:
    order_id = insert_order()

    order = repo.get(order_id)

    assert isinstance(order, OrderDTO)
    assert order.status == "CREATED"
    assert order.courier_id is None
    assert order.delivery_attempts == 0
    assert order.version == 0
    assert order.recipient_name == "Ali"


def test_get_returns_none_for_unknown_id(repo) -> None:
    assert repo.get(uuid4()) is None


def test_get_by_reference_finds_the_order(repo, insert_order) -> None:
    order_id = insert_order(reference="CT-ABC234")

    assert repo.get_by_reference("CT-ABC234").id == order_id


def test_get_by_reference_returns_none_for_unknown_reference(repo) -> None:
    assert repo.get_by_reference("CT-NOTFOUND") is None


# ------------------------------------------------------- update_if_version


def test_update_with_matching_version_applies_changes_and_bumps_version(
    repo, insert_order, insert_courier
) -> None:
    order_id = insert_order()
    courier_id = insert_courier()

    updated = repo.update_if_version(
        order_id, expected_version=0, changes={"status": "ASSIGNED", "courier_id": courier_id}
    )

    assert updated == 1
    order = repo.get(order_id)
    assert order.status == "ASSIGNED"
    assert order.courier_id == courier_id
    assert order.version == 1


def test_update_with_stale_version_returns_zero_and_changes_nothing(repo, insert_order) -> None:
    order_id = insert_order()
    repo.update_if_version(order_id, expected_version=0, changes={"status": "CANCELLED"})

    updated = repo.update_if_version(order_id, expected_version=0, changes={"status": "ASSIGNED"})

    assert updated == 0
    order = repo.get(order_id)
    assert order.status == "CANCELLED"
    assert order.version == 1


def test_update_can_clear_the_courier(repo, insert_order, insert_courier) -> None:
    order_id = insert_order(status="ASSIGNED", courier_id=insert_courier())

    repo.update_if_version(
        order_id, expected_version=0, changes={"status": "CREATED", "courier_id": None}
    )

    assert repo.get(order_id).courier_id is None


def test_update_can_set_delivery_attempts(repo, insert_order) -> None:
    order_id = insert_order(status="IN_TRANSIT")

    repo.update_if_version(
        order_id, expected_version=0, changes={"status": "FAILED", "delivery_attempts": 1}
    )

    assert repo.get(order_id).delivery_attempts == 1


@pytest.mark.parametrize("field", ["version", "id", "reference", "updated_at", "unknown"])
def test_update_rejects_fields_it_does_not_own(repo, insert_order, field) -> None:
    order_id = insert_order()

    with pytest.raises(ValueError, match=field):
        repo.update_if_version(order_id, expected_version=0, changes={field: "x"})


def test_get_after_update_returns_fresh_values(repo, insert_order) -> None:
    order_id = insert_order()
    repo.get(order_id)  # puts the row in the session's identity map

    repo.update_if_version(order_id, expected_version=0, changes={"status": "CANCELLED"})

    assert repo.get(order_id).status == "CANCELLED"


def test_update_flushes_but_does_not_commit(engine, committed_order) -> None:
    with Session(engine) as db:
        OrdersRepository(db).update_if_version(
            committed_order, expected_version=0, changes={"status": "CANCELLED"}
        )

        with engine.connect() as other:
            status = other.execute(
                text("SELECT status FROM orders WHERE id = :id"), {"id": committed_order}
            ).scalar_one()

        assert status == "CREATED"
        db.rollback()


def test_second_writer_with_the_same_version_loses(engine, committed_order) -> None:
    """Two dispatchers read version 0; the first commit wins, the second gets 0 rows (BR-9)."""
    with Session(engine) as first, Session(engine) as second:
        assert OrdersRepository(first).get(committed_order).version == 0
        assert OrdersRepository(second).get(committed_order).version == 0

        won = OrdersRepository(first).update_if_version(
            committed_order, expected_version=0, changes={"status": "ASSIGNED"}
        )
        first.commit()
        lost = OrdersRepository(second).update_if_version(
            committed_order, expected_version=0, changes={"status": "CANCELLED"}
        )
        second.rollback()

    assert (won, lost) == (1, 0)
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT status, version FROM orders WHERE id = :id"), {"id": committed_order}
        ).one()
    assert (row.status, row.version) == ("ASSIGNED", 1)


# ------------------------------------------------------ count_active_orders


def test_count_active_orders_counts_only_active_statuses(
    repo, insert_order, insert_courier
) -> None:
    courier_id = insert_courier()
    for status in STATUSES:
        insert_order(status=status, courier_id=courier_id)

    # ASSIGNED, PICKED_UP, IN_TRANSIT and FAILED count; CREATED, DELIVERED, CANCELLED do not.
    assert repo.count_active_orders(courier_id) == 4


def test_count_active_orders_includes_failed(repo, insert_order, insert_courier) -> None:
    courier_id = insert_courier()
    insert_order(status="FAILED", courier_id=courier_id, delivery_attempts=1)

    assert repo.count_active_orders(courier_id) == 1


def test_count_active_orders_ignores_other_couriers(repo, insert_order, insert_courier) -> None:
    mine, other = insert_courier(), insert_courier()
    insert_order(status="ASSIGNED", courier_id=other)

    assert repo.count_active_orders(mine) == 0


def test_count_active_orders_for_unknown_courier_is_zero(repo) -> None:
    assert repo.count_active_orders(uuid4()) == 0

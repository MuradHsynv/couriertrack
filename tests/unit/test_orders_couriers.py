"""Mock-based unit tests for the orders and couriers business logic (R2-S6, Prompt 2C).

No database: repositories, the history port, the active-order counter and the
Session are test doubles built with create_autospec, so a renamed method on the
real class makes these tests fail instead of silently passing. Covers:
- reference format and collision retry (OrderService.create_order),
- active-order counting including FAILED (OrdersRepository.count_active_orders),
- the courier deactivation guard (CourierService.set_active, BR-6).
"""

import re
from datetime import UTC, datetime
from unittest.mock import MagicMock, create_autospec
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

from couriertrack.couriers.ports import ActiveOrderCounter, CourierDTO
from couriertrack.couriers.repository import CouriersRepository
from couriertrack.couriers.service import CourierService
from couriertrack.orders.ports import OrderDTO
from couriertrack.orders.repository import DuplicateReference, OrdersRepository
from couriertrack.orders.service import (
    MAX_REFERENCE_ATTEMPTS,
    OrderService,
    ReferenceGenerationError,
)
from couriertrack.shared.config import ACTIVE_ORDER_STATUSES
from couriertrack.shared.errors import CourierHasActiveOrders, CourierNotFound
from couriertrack.tracking.ports import HistoryPort

REFERENCE = re.compile(r"^CT-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{6}$")
ADDRESS = {"recipient_name": "Ali", "pickup_address": "Baku 1", "dropoff_address": "Baku 2"}
NOW = datetime(2026, 12, 12, tzinfo=UTC)


def order_dto(reference: str = "CT-7KQ2MX") -> OrderDTO:
    return OrderDTO(
        id=uuid4(),
        reference=reference,
        status="CREATED",
        courier_id=None,
        delivery_attempts=0,
        version=0,
        created_at=NOW,
        updated_at=NOW,
        **ADDRESS,
    )


def courier_dto(is_active: bool = True) -> CourierDTO:
    return CourierDTO(
        id=uuid4(), name="Ali", phone="+994501112233", is_active=is_active, created_at=NOW
    )


# ===================================================================== orders


@pytest.fixture
def order_parts():
    """(session, repository, history) doubles; attached to one parent to record call order."""
    parent = MagicMock()
    session = create_autospec(Session, instance=True)
    repository = create_autospec(OrdersRepository, instance=True)
    history = create_autospec(HistoryPort, instance=True)
    parent.attach_mock(session, "session")
    parent.attach_mock(repository, "repository")
    parent.attach_mock(history, "history")
    return parent, session, repository, history


def test_create_order_uses_a_ct_reference_from_the_default_generator(order_parts) -> None:
    _, session, repository, history = order_parts
    repository.add.side_effect = lambda **kw: order_dto(kw["reference"])

    order = OrderService(session, repository, history).create_order(**ADDRESS, actor="system")

    reference = repository.add.call_args.kwargs["reference"]
    assert REFERENCE.fullmatch(reference)
    assert order.reference == reference


def test_create_order_retries_until_a_reference_is_free(order_parts) -> None:
    _, session, repository, history = order_parts
    created = order_dto("CT-BBBBBB")
    repository.add.side_effect = [DuplicateReference("x"), DuplicateReference("x"), created]
    references = iter(["CT-AAAAAA", "CT-AAAAAA", "CT-BBBBBB"])
    service = OrderService(session, repository, history, new_reference=lambda: next(references))

    order = service.create_order(**ADDRESS, actor="dispatcher:test")

    assert order is created
    tried = [c.kwargs["reference"] for c in repository.add.call_args_list]
    assert tried == ["CT-AAAAAA", "CT-AAAAAA", "CT-BBBBBB"]
    history.append.assert_called_once_with(
        created.id, None, "CREATED", "dispatcher:test", "order created"
    )
    session.commit.assert_called_once_with()


def test_create_order_gives_up_after_max_attempts_without_writing(order_parts) -> None:
    _, session, repository, history = order_parts
    repository.add.side_effect = DuplicateReference("x")

    with pytest.raises(ReferenceGenerationError):
        OrderService(session, repository, history).create_order(**ADDRESS, actor="system")

    assert MAX_REFERENCE_ATTEMPTS == 5
    assert repository.add.call_count == MAX_REFERENCE_ATTEMPTS
    history.append.assert_not_called()
    session.commit.assert_not_called()


def test_create_order_writes_history_before_the_single_commit(order_parts) -> None:
    parent, session, repository, history = order_parts
    repository.add.return_value = order_dto()

    OrderService(session, repository, history).create_order(**ADDRESS, actor="system")

    calls = [name for name, *_ in parent.mock_calls]
    assert calls == ["repository.add", "history.append", "session.commit"]


# ------------------------------------------------------ count_active_orders


def test_active_statuses_are_the_four_where_the_courier_holds_the_parcel() -> None:
    assert frozenset({"ASSIGNED", "PICKED_UP", "IN_TRANSIT", "FAILED"}) == ACTIVE_ORDER_STATUSES


def test_count_active_orders_counts_failed_and_only_active_statuses_for_that_courier() -> None:
    session = create_autospec(Session, instance=True)
    session.scalar.return_value = 3
    courier_id = uuid4()

    count = OrdersRepository(session).count_active_orders(courier_id)

    assert count == 3
    statement = session.scalar.call_args.args[0]
    sql = str(
        statement.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    )
    for status in ("ASSIGNED", "PICKED_UP", "IN_TRANSIT", "FAILED"):
        assert f"'{status}'" in sql
    for status in ("CREATED", "DELIVERED", "CANCELLED"):
        assert f"'{status}'" not in sql
    assert courier_id.hex in sql.replace("-", "")
    assert "count(" in sql.lower()


# =================================================================== couriers


@pytest.fixture
def courier_parts():
    """(parent, session, repository, counter) doubles sharing one call log."""
    parent = MagicMock()
    session = create_autospec(Session, instance=True)
    repository = create_autospec(CouriersRepository, instance=True)
    counter = create_autospec(ActiveOrderCounter, instance=True)
    parent.attach_mock(session, "session")
    parent.attach_mock(repository, "repository")
    parent.attach_mock(counter, "counter")
    return parent, session, repository, counter


def test_deactivation_is_blocked_while_the_courier_has_active_orders(courier_parts) -> None:
    _, session, repository, counter = courier_parts
    courier = courier_dto()
    repository.get_for_update.return_value = courier
    counter.count_active_orders.return_value = 2

    with pytest.raises(CourierHasActiveOrders) as exc_info:
        CourierService(session, repository).set_active(courier.id, False, counter)

    assert exc_info.value.details == {"active_orders": 2}
    repository.update_active.assert_not_called()
    session.commit.assert_not_called()
    session.rollback.assert_called_once_with()  # releases the courier row lock at once


def test_deactivation_succeeds_without_active_orders(courier_parts) -> None:
    _, session, repository, counter = courier_parts
    courier = courier_dto()
    repository.get_for_update.return_value = courier
    counter.count_active_orders.return_value = 0
    repository.update_active.return_value = courier_dto(is_active=False)

    result = CourierService(session, repository).set_active(courier.id, False, counter)

    assert result.is_active is False
    repository.update_active.assert_called_once_with(courier.id, False)
    session.commit.assert_called_once_with()


def test_deactivation_locks_the_courier_before_counting(courier_parts) -> None:
    parent, session, repository, counter = courier_parts
    courier = courier_dto()
    repository.get_for_update.return_value = courier
    counter.count_active_orders.return_value = 0
    repository.update_active.return_value = courier_dto(is_active=False)

    CourierService(session, repository).set_active(courier.id, False, counter)

    calls = [name for name, *_ in parent.mock_calls]
    assert calls == [
        "repository.get_for_update",
        "counter.count_active_orders",
        "repository.update_active",
        "session.commit",
    ]


def test_reactivation_does_not_count_orders(courier_parts) -> None:
    _, session, repository, counter = courier_parts
    courier = courier_dto(is_active=False)
    repository.get_for_update.return_value = courier
    repository.update_active.return_value = courier_dto(is_active=True)

    CourierService(session, repository).set_active(courier.id, True, counter)

    counter.count_active_orders.assert_not_called()
    session.commit.assert_called_once_with()


def test_unknown_courier_raises_not_found_and_rolls_back(courier_parts) -> None:
    _, session, repository, counter = courier_parts
    repository.get_for_update.return_value = None

    with pytest.raises(CourierNotFound):
        CourierService(session, repository).set_active(uuid4(), False, counter)

    counter.count_active_orders.assert_not_called()
    session.rollback.assert_called_once_with()
    session.commit.assert_not_called()

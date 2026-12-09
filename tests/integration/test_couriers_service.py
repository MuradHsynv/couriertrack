"""Integration tests for CourierService (R2-S3) against real PostgreSQL.

The real ActiveOrderCounter lives in orders/repository.py (Day 3, R2-S4), so the
deactivation guard (BR-6) is tested with fake counters, as Prompt 2B prescribes.
"""

from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from couriertrack.couriers.repository import CouriersRepository
from couriertrack.couriers.service import CourierService
from couriertrack.shared.errors import CourierHasActiveOrders, CourierNotFound


class FakeCounter:
    """Stands in for ActiveOrderCounter: always reports `active` orders."""

    def __init__(self, active: int) -> None:
        self.active = active
        self.calls: list = []

    def count_active_orders(self, courier_id) -> int:
        self.calls.append(courier_id)
        return self.active


class ExplodingCounter:
    """Fails the test if the service asks for a count it does not need."""

    def count_active_orders(self, courier_id) -> int:
        raise AssertionError("count_active_orders must not be called when activating")


@pytest.fixture
def service(session) -> CourierService:
    return CourierService(session, CouriersRepository(session))


def test_create_courier_returns_an_active_courier(service) -> None:
    courier = service.create_courier(name="Ali", phone="+994501112233")

    assert courier.name == "Ali"
    assert courier.is_active is True


def test_create_courier_is_persisted(service, session) -> None:
    courier = service.create_courier(name="Ali", phone="+994501112233")

    assert CouriersRepository(session).get(courier.id) == courier


def test_list_couriers_filters_by_active_flag(service) -> None:
    active = service.create_courier(name="Active", phone="+994501111111")
    inactive = service.create_courier(name="Inactive", phone="+994502222222")
    service.set_active(inactive.id, False, FakeCounter(active=0))

    active_ids = {c.id for c in service.list_couriers(is_active=True)}

    assert active.id in active_ids
    assert inactive.id not in active_ids


def test_set_active_deactivates_a_courier_without_active_orders(service) -> None:
    courier = service.create_courier(name="Ali", phone="+994501112233")
    counter = FakeCounter(active=0)

    updated = service.set_active(courier.id, False, counter)

    assert updated.is_active is False
    assert counter.calls == [courier.id]


def test_set_active_blocks_deactivation_with_active_orders(service, session) -> None:
    courier = service.create_courier(name="Ali", phone="+994501112233")

    with pytest.raises(CourierHasActiveOrders) as exc_info:
        service.set_active(courier.id, False, FakeCounter(active=2))

    assert exc_info.value.status_code == 409
    assert exc_info.value.details == {"active_orders": 2}
    assert CouriersRepository(session).get(courier.id).is_active is True


def test_set_active_reactivation_does_not_count_orders(service) -> None:
    courier = service.create_courier(name="Ali", phone="+994501112233")
    service.set_active(courier.id, False, FakeCounter(active=0))

    updated = service.set_active(courier.id, True, ExplodingCounter())

    assert updated.is_active is True


def test_set_active_unknown_courier_raises_not_found(service) -> None:
    with pytest.raises(CourierNotFound):
        service.set_active(uuid4(), False, FakeCounter(active=0))


def test_rejected_deactivation_releases_the_row_lock(engine, committed_courier) -> None:
    with Session(engine) as db:
        service = CourierService(db, CouriersRepository(db))

        with pytest.raises(CourierHasActiveOrders):
            service.set_active(committed_courier, False, FakeCounter(active=1))

        # The session is still open, but the rejection must already have released the lock.
        with engine.connect() as other:
            other.execute(
                text("SELECT id FROM couriers WHERE id = :id FOR UPDATE NOWAIT"),
                {"id": committed_courier},
            )

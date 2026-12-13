"""Real multi-connection PostgreSQL concurrency tests (BR-5, BR-9, GS-07, GS-13)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from couriertrack.couriers.repository import CouriersRepository
from couriertrack.orders.repository import OrdersRepository
from couriertrack.shared.config import settings
from couriertrack.shared.errors import CourierAtCapacity, VersionConflict
from couriertrack.tracking.history import HistoryRepository
from couriertrack.tracking.transitions import OrderStatus

tracking_engine_mod = pytest.importorskip(
    "couriertrack.tracking.engine",
    reason="Waiting for Royal's tracking/engine.py PR to merge",
)
StatusEngine = tracking_engine_mod.StatusEngine


def _build_engine(db_session: Session) -> object:
    orders_repo = OrdersRepository(db_session)
    return StatusEngine(
        session=db_session,
        orders_port=orders_repo,
        couriers_port=CouriersRepository(db_session),
        active_counter=orders_repo,
        history_port=HistoryRepository(db_session),
    )


def test_capacity_race(engine: Engine) -> None:
    """GS-07 (BR-5): Two simultaneous assignments for the 5th slot — one wins, one gets 409."""
    courier_id = uuid4()
    pre_order_ids = [uuid4() for _ in range(settings.MAX_ACTIVE_ORDERS - 1)]
    race_order_1 = uuid4()
    race_order_2 = uuid4()
    all_order_ids = [*pre_order_ids, race_order_1, race_order_2]

    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO couriers (id, name, phone, is_active) "
                    "VALUES (:id, 'Race Courier', '+994509990001', true)"
                ),
                {"id": courier_id},
            )
            for idx, oid in enumerate(pre_order_ids):
                conn.execute(
                    text(
                        "INSERT INTO orders "
                        "(id, reference, recipient_name, pickup_address, dropoff_address, "
                        "status, courier_id) "
                        "VALUES (:id, :ref, 'R', 'P', 'D', 'ASSIGNED', :cid)"
                    ),
                    {"id": oid, "ref": f"CT-RACE-PRE-{idx}-{uuid4().hex[:6]}", "cid": courier_id},
                )
            for idx, oid in enumerate((race_order_1, race_order_2)):
                conn.execute(
                    text(
                        "INSERT INTO orders "
                        "(id, reference, recipient_name, pickup_address, dropoff_address, status) "
                        "VALUES (:id, :ref, 'R', 'P', 'D', 'CREATED')"
                    ),
                    {"id": oid, "ref": f"CT-RACE-NEW-{idx}-{uuid4().hex[:6]}"},
                )

        barrier = Barrier(2)

        def worker(order_id: UUID) -> str:
            with Session(engine) as db:
                status_engine = _build_engine(db)
                barrier.wait(timeout=5)
                try:
                    status_engine.change_status(
                        order_id,
                        OrderStatus.ASSIGNED.value,
                        actor="dispatcher:race",
                        courier_id=courier_id,
                    )
                    return "OK"
                except CourierAtCapacity:
                    return "COURIER_AT_CAPACITY"

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(worker, race_order_1)
            f2 = pool.submit(worker, race_order_2)
            outcomes = sorted([f1.result(timeout=10), f2.result(timeout=10)])

        assert outcomes == ["COURIER_AT_CAPACITY", "OK"]

        with engine.connect() as conn:
            assigned_count = conn.execute(
                text(
                    "SELECT count(*) FROM orders "
                    "WHERE courier_id = :cid "
                    "AND status IN ('ASSIGNED', 'PICKED_UP', 'IN_TRANSIT', 'FAILED')"
                ),
                {"cid": courier_id},
            ).scalar_one()
            race_rows = conn.execute(
                text("SELECT id, status, courier_id FROM orders WHERE id = ANY(:ids)"),
                {"ids": [race_order_1, race_order_2]},
            ).all()
            history_count = conn.execute(
                text("SELECT count(*) FROM status_history WHERE order_id = ANY(:ids)"),
                {"ids": [race_order_1, race_order_2]},
            ).scalar_one()

        assert assigned_count == settings.MAX_ACTIVE_ORDERS
        assert sorted(r.status for r in race_rows) == ["ASSIGNED", "CREATED"]
        assert sum(1 for r in race_rows if r.courier_id == courier_id) == 1
        assert sum(1 for r in race_rows if r.courier_id is None) == 1
        assert history_count == 1

    finally:
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM status_history WHERE order_id = ANY(:ids)"),
                {"ids": all_order_ids},
            )
            conn.execute(
                text("DELETE FROM orders WHERE id = ANY(:ids)"),
                {"ids": all_order_ids},
            )
            conn.execute(text("DELETE FROM couriers WHERE id = :cid"), {"cid": courier_id})


def test_simultaneous_updates(engine: Engine) -> None:
    """GS-13 (BR-9): Two concurrent updates with same expected_version — one wins, one gets 409."""
    courier_id = uuid4()
    order_id = uuid4()

    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO couriers (id, name, phone, is_active) "
                    "VALUES (:id, 'Optimistic Courier', '+994509990002', true)"
                ),
                {"id": courier_id},
            )
            conn.execute(
                text(
                    "INSERT INTO orders "
                    "(id, reference, recipient_name, pickup_address, dropoff_address, "
                    "status, courier_id, version) "
                    "VALUES (:id, :ref, 'R', 'P', 'D', 'IN_TRANSIT', :cid, 3)"
                ),
                {"id": order_id, "ref": f"CT-OPT-{uuid4().hex[:8]}", "cid": courier_id},
            )

        barrier = Barrier(2)

        def worker(target_status: str) -> str:
            with Session(engine) as db:
                status_engine = _build_engine(db)
                barrier.wait(timeout=5)
                try:
                    status_engine.change_status(
                        order_id,
                        target_status,
                        actor=f"dispatcher:{target_status}",
                        expected_version=3,
                    )
                    return "OK"
                except VersionConflict:
                    return "VERSION_CONFLICT"

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(worker, OrderStatus.DELIVERED.value)
            f2 = pool.submit(worker, OrderStatus.FAILED.value)
            outcomes = sorted([f1.result(timeout=10), f2.result(timeout=10)])

        assert outcomes == ["OK", "VERSION_CONFLICT"]

        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT status, version FROM orders WHERE id = :id"),
                {"id": order_id},
            ).one()
            history_count = conn.execute(
                text("SELECT count(*) FROM status_history WHERE order_id = :id"),
                {"id": order_id},
            ).scalar_one()

        assert row.version == 4
        assert row.status in {OrderStatus.DELIVERED.value, OrderStatus.FAILED.value}
        assert history_count == 1

    finally:
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM status_history WHERE order_id = :id"),
                {"id": order_id},
            )
            conn.execute(text("DELETE FROM orders WHERE id = :id"), {"id": order_id})
            conn.execute(text("DELETE FROM couriers WHERE id = :cid"), {"cid": courier_id})

"""Shared fixtures for integration tests that need real PostgreSQL.

Murad's tests/conftest.py (Day 3, R1-S7) may later replace these with the
team-wide fixtures; until then they keep the integration suites consistent.
"""

import itertools
import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from couriertrack.shared.config import settings

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def engine():
    """Engine for the test database, migrated to head; skipped locally if Postgres is down."""
    db_engine = create_engine(settings.DATABASE_URL)
    try:
        with db_engine.connect():
            pass
    except OperationalError:
        if os.getenv("CI"):
            raise
        pytest.skip("PostgreSQL is not reachable; run `docker compose up -d db`")
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    yield db_engine
    db_engine.dispose()


@pytest.fixture
def session(engine):
    """A Session inside an outer transaction that is always rolled back.

    commit() inside the code under test only releases a SAVEPOINT, so tests
    can exercise real commits and still leave the database empty.
    """
    connection = engine.connect()
    outer = connection.begin()
    db_session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield db_session
    db_session.close()
    outer.rollback()
    connection.close()


@pytest.fixture
def insert_courier(session):
    """Insert a courier row in the test session; returns its id."""

    def _insert(name: str = "Test Courier", phone: str = "+994501112233", is_active: bool = True):
        courier_id = uuid4()
        session.execute(
            text(
                "INSERT INTO couriers (id, name, phone, is_active) "
                "VALUES (:id, :name, :phone, :is_active)"
            ),
            {"id": courier_id, "name": name, "phone": phone, "is_active": is_active},
        )
        return courier_id

    return _insert


@pytest.fixture
def insert_order(session):
    """Insert an order row in the test session (the order service comes in R2-S5)."""
    numbers = itertools.count(1)

    def _insert(
        status: str = "CREATED",
        courier_id=None,
        delivery_attempts: int = 0,
        reference: str | None = None,
    ):
        order_id = uuid4()
        session.execute(
            text(
                "INSERT INTO orders (id, reference, recipient_name, pickup_address, "
                "dropoff_address, status, courier_id, delivery_attempts) VALUES "
                "(:id, :reference, 'Ali', 'Baku 1', 'Baku 2', :status, :courier_id, :attempts)"
            ),
            {
                "id": order_id,
                "reference": reference or f"CT-T{next(numbers):05d}",
                "status": status,
                "courier_id": courier_id,
                "attempts": delivery_attempts,
            },
        )
        return order_id

    return _insert


@pytest.fixture
def committed_order(engine):
    """An order other connections can see (needed for concurrency tests); deleted afterwards."""
    order_id = uuid4()
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO orders (id, reference, recipient_name, pickup_address, "
                "dropoff_address) VALUES (:id, :ref, 'Ali', 'Baku 1', 'Baku 2')"
            ),
            {"id": order_id, "ref": f"CT-C{order_id.hex[:6].upper()}"},
        )
    yield order_id
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM orders WHERE id = :id"), {"id": order_id})


@pytest.fixture
def committed_courier(engine):
    """A courier other connections can see (needed for lock tests); deleted afterwards."""
    courier_id = uuid4()
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO couriers (id, name, phone) VALUES (:id, 'Lock Test', '+994500000000')"
            ),
            {"id": courier_id},
        )
    yield courier_id
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM couriers WHERE id = :id"), {"id": courier_id})

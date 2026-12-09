"""Shared fixtures for integration tests that need real PostgreSQL.

Murad's tests/conftest.py (Day 3, R1-S7) may later replace these with the
team-wide fixtures; until then they keep the integration suites consistent.
"""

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

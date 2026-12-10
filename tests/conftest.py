"""Root pytest fixtures shared across unit, integration, and hard-part suites."""

import os
from collections.abc import Generator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from couriertrack.main import app
from couriertrack.shared.config import settings
from couriertrack.shared.db import get_db

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    """Session-scoped PostgreSQL engine migrated to Alembic head."""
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
def session(engine: Engine) -> Generator[Session, None, None]:
    """Transactional Session wrapped in a SAVEPOINT so commits roll back cleanly."""
    connection = engine.connect()
    outer_tx = connection.begin()
    db_session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield db_session
    finally:
        db_session.close()
        outer_tx.rollback()
        connection.close()


@pytest.fixture
def committed_courier(engine: Engine) -> Generator[UUID, None, None]:
    """Courier committed in its own transaction for multi-connection lock tests."""
    courier_id = uuid4()
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO couriers (id, name, phone) "
                "VALUES (:id, 'Lock Test Courier', '+994500000000')"
            ),
            {"id": courier_id},
        )
    try:
        yield courier_id
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM couriers WHERE id = :id"), {"id": courier_id})


@pytest.fixture
def client(session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the rolled-back test session."""
    app.dependency_overrides[get_db] = lambda: session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()

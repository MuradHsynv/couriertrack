"""Integration tests for CouriersRepository against real PostgreSQL.

The repository must implement CouriersPort, only flush() (never commit), and
get_for_update() must take a real row lock: that lock is what stops two
dispatchers from overfilling a courier at the same moment (BR-5).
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

from couriertrack.couriers.ports import CourierDTO, CouriersPort
from couriertrack.couriers.repository import CouriersRepository
from couriertrack.shared.config import settings

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def engine():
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
    """A Session inside an outer transaction that is always rolled back."""
    connection = engine.connect()
    outer = connection.begin()
    db_session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield db_session
    db_session.close()
    outer.rollback()
    connection.close()


@pytest.fixture
def repo(session) -> CouriersRepository:
    return CouriersRepository(session)


@pytest.fixture
def committed_courier(engine):
    """A courier that other connections can see; deleted again afterwards."""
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


def test_repository_satisfies_the_couriers_port(repo) -> None:
    port: CouriersPort = repo

    assert callable(port.get_for_update)


def test_add_returns_an_active_courier_dto(repo) -> None:
    courier = repo.add(name="Ali", phone="+994501112233")

    assert isinstance(courier, CourierDTO)
    assert courier.name == "Ali"
    assert courier.phone == "+994501112233"
    assert courier.is_active is True
    assert courier.created_at is not None


def test_add_flushes_but_does_not_commit(engine, repo, session) -> None:
    courier = repo.add(name="Ali", phone="+994501112233")

    with engine.connect() as other:
        visible = other.execute(
            text("SELECT count(*) FROM couriers WHERE id = :id"), {"id": courier.id}
        ).scalar_one()

    assert visible == 0  # another connection cannot see uncommitted rows


def test_get_returns_none_for_unknown_id(repo) -> None:
    assert repo.get(uuid4()) is None


def test_get_for_update_returns_the_courier(repo) -> None:
    created = repo.add(name="Ali", phone="+994501112233")

    locked = repo.get_for_update(created.id)

    assert locked == created


def test_get_for_update_returns_none_for_unknown_id(repo) -> None:
    assert repo.get_for_update(uuid4()) is None


def test_get_for_update_locks_the_row_until_the_transaction_ends(engine, committed_courier) -> None:
    with Session(engine) as first:
        CouriersRepository(first).get_for_update(committed_courier)

        with engine.connect() as second:
            with pytest.raises(OperationalError, match="could not obtain lock"):
                second.execute(
                    text("SELECT id FROM couriers WHERE id = :id FOR UPDATE NOWAIT"),
                    {"id": committed_courier},
                )
            second.rollback()

        first.rollback()

    with engine.connect() as third:
        third.execute(
            text("SELECT id FROM couriers WHERE id = :id FOR UPDATE NOWAIT"),
            {"id": committed_courier},
        )  # lock released: no error


def test_list_couriers_filters_by_active_flag(repo) -> None:
    active = repo.add(name="Active", phone="+994501111111")
    inactive = repo.add(name="Inactive", phone="+994502222222")
    repo.update_active(inactive.id, is_active=False)

    all_ids = {c.id for c in repo.list_couriers()}
    active_ids = {c.id for c in repo.list_couriers(is_active=True)}
    inactive_ids = {c.id for c in repo.list_couriers(is_active=False)}

    assert {active.id, inactive.id} <= all_ids
    assert active.id in active_ids and inactive.id not in active_ids
    assert inactive.id in inactive_ids and active.id not in inactive_ids


def test_update_active_changes_the_flag(repo) -> None:
    courier = repo.add(name="Ali", phone="+994501112233")

    updated = repo.update_active(courier.id, is_active=False)

    assert updated is not None
    assert updated.is_active is False
    assert repo.get(courier.id).is_active is False


def test_update_active_returns_none_for_unknown_id(repo) -> None:
    assert repo.update_active(uuid4(), is_active=False) is None

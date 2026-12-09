"""Schema tests for Alembic migrations 001 (couriers) and 002 (orders).

They run against real PostgreSQL (playbook section 6.2): the tables, defaults,
CHECK constraints and indexes are the database's last line of defence for the
business rules, so we prove they exist instead of trusting the migration code.
"""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError, OperationalError

from couriertrack.shared.config import settings

ROOT = Path(__file__).resolve().parents[2]


def alembic_config() -> Config:
    return Config(str(ROOT / "alembic.ini"))


# --------------------------------------------------------------------------
# Migration chain (no database needed)
# --------------------------------------------------------------------------


def test_migration_chain_is_linear_001_then_002() -> None:
    script = ScriptDirectory.from_config(alembic_config())

    assert script.get_revision("001").down_revision is None
    assert script.get_revision("002").down_revision == "001"
    assert len(script.get_heads()) == 1


# --------------------------------------------------------------------------
# Real schema (needs PostgreSQL)
# --------------------------------------------------------------------------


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
    command.upgrade(alembic_config(), "head")
    yield db_engine
    db_engine.dispose()


@pytest.fixture
def conn(engine):
    """A connection whose work is always rolled back, so tests leave no rows."""
    with engine.connect() as connection:
        transaction = connection.begin()
        yield connection
        transaction.rollback()


def insert_courier(conn, name: str = "Test Courier", phone: str = "+994501112233"):
    courier_id = uuid4()
    conn.execute(
        text("INSERT INTO couriers (id, name, phone) VALUES (:id, :name, :phone)"),
        {"id": courier_id, "name": name, "phone": phone},
    )
    return courier_id


def insert_order(conn, reference: str = "CT-TEST01", **overrides):
    values = {
        "id": uuid4(),
        "reference": reference,
        "recipient_name": "Ali",
        "pickup_address": "Baku 1",
        "dropoff_address": "Baku 2",
    }
    values.update(overrides)
    columns = ", ".join(values)
    params = ", ".join(f":{key}" for key in values)
    conn.execute(text(f"INSERT INTO orders ({columns}) VALUES ({params})"), values)  # noqa: S608
    return values["id"]


def test_couriers_table_has_expected_columns(engine) -> None:
    columns = {c["name"] for c in inspect(engine).get_columns("couriers")}

    assert columns == {"id", "name", "phone", "is_active", "created_at"}


def test_new_courier_is_active_by_default(conn) -> None:
    courier_id = insert_courier(conn)

    is_active = conn.execute(
        text("SELECT is_active FROM couriers WHERE id = :id"), {"id": courier_id}
    ).scalar_one()

    assert is_active is True


@pytest.mark.parametrize("field", ["name", "phone"])
def test_courier_blank_name_or_phone_is_rejected(conn, field) -> None:
    blank = {"name": "Test Courier", "phone": "+994501112233", field: "   "}

    with pytest.raises(IntegrityError), conn.begin_nested():
        insert_courier(conn, **blank)


def test_orders_table_has_expected_columns(engine) -> None:
    columns = {c["name"] for c in inspect(engine).get_columns("orders")}

    assert columns == {
        "id",
        "reference",
        "recipient_name",
        "pickup_address",
        "dropoff_address",
        "status",
        "courier_id",
        "delivery_attempts",
        "version",
        "created_at",
        "updated_at",
    }


def test_new_order_defaults(conn) -> None:
    order_id = insert_order(conn)

    row = conn.execute(
        text("SELECT status, courier_id, delivery_attempts, version FROM orders WHERE id = :id"),
        {"id": order_id},
    ).one()

    assert row.status == "CREATED"
    assert row.courier_id is None
    assert row.delivery_attempts == 0
    assert row.version == 0


@pytest.mark.parametrize(
    "status",
    ["CREATED", "ASSIGNED", "PICKED_UP", "IN_TRANSIT", "DELIVERED", "FAILED", "CANCELLED"],
)
def test_order_accepts_each_of_the_seven_statuses(conn, status) -> None:
    insert_order(conn, status=status)


def test_order_rejects_unknown_status(conn) -> None:
    with pytest.raises(IntegrityError), conn.begin_nested():
        insert_order(conn, status="GARBAGE")


def test_order_rejects_negative_delivery_attempts(conn) -> None:
    with pytest.raises(IntegrityError), conn.begin_nested():
        insert_order(conn, delivery_attempts=-1)


def test_order_reference_is_unique(conn) -> None:
    insert_order(conn, reference="CT-SAME01")

    with pytest.raises(IntegrityError), conn.begin_nested():
        insert_order(conn, reference="CT-SAME01")


def test_order_courier_must_exist(conn) -> None:
    with pytest.raises(IntegrityError), conn.begin_nested():
        insert_order(conn, courier_id=uuid4())


def test_order_can_reference_an_existing_courier(conn) -> None:
    courier_id = insert_courier(conn)

    insert_order(conn, courier_id=courier_id)


def test_orders_indexes_exist(engine) -> None:
    indexes = {ix["name"]: ix["column_names"] for ix in inspect(engine).get_indexes("orders")}

    assert indexes["idx_orders_status"] == ["status"]
    assert indexes["idx_orders_courier_id"] == ["courier_id"]

"""Unit tests for the orders request/response schemas (no database).

Prompt 2C: recipient_name, pickup_address, dropoff_address are trimmed,
non-empty and at most 300 characters.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from couriertrack.orders.ports import OrderDTO
from couriertrack.orders.schemas import OrderCreate, OrderOut

VALID = {"recipient_name": "Ali", "pickup_address": "Baku 1", "dropoff_address": "Baku 2"}
FIELDS = list(VALID)


def test_create_strips_surrounding_whitespace() -> None:
    body = OrderCreate(
        recipient_name="  Ali ", pickup_address=" Baku 1", dropoff_address="Baku 2  "
    )

    assert body.model_dump() == VALID


@pytest.mark.parametrize("field", FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_create_rejects_blank_fields(field, blank) -> None:
    with pytest.raises(ValidationError):
        OrderCreate(**{**VALID, field: blank})


@pytest.mark.parametrize("field", FIELDS)
def test_create_accepts_300_chars_and_rejects_301(field) -> None:
    OrderCreate(**{**VALID, field: "a" * 300})

    with pytest.raises(ValidationError):
        OrderCreate(**{**VALID, field: "a" * 301})


@pytest.mark.parametrize("field", FIELDS)
def test_create_requires_every_field(field) -> None:
    body = {k: v for k, v in VALID.items() if k != field}

    with pytest.raises(ValidationError):
        OrderCreate(**body)


def test_out_is_built_from_an_order_dto() -> None:
    now = datetime.now(UTC)
    dto = OrderDTO(
        id=uuid4(),
        reference="CT-7KQ2MX",
        recipient_name="Ali",
        pickup_address="Baku 1",
        dropoff_address="Baku 2",
        status="CREATED",
        courier_id=None,
        delivery_attempts=0,
        version=0,
        created_at=now,
        updated_at=now,
    )

    out = OrderOut.model_validate(dto)

    assert out.model_dump() == dto.__dict__

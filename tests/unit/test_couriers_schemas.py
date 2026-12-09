"""Unit tests for the couriers request/response schemas (no database).

Limits come from Prompt 2B: name 1..120 chars, phone 3..40 chars, whitespace stripped.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from couriertrack.couriers.ports import CourierDTO
from couriertrack.couriers.schemas import CourierCreate, CourierOut, CourierUpdateActive


def test_create_strips_surrounding_whitespace() -> None:
    body = CourierCreate(name="  Ali Valiyev  ", phone=" +994501112233 ")

    assert body.name == "Ali Valiyev"
    assert body.phone == "+994501112233"


@pytest.mark.parametrize("name", ["", "   "])
def test_create_rejects_blank_name(name) -> None:
    with pytest.raises(ValidationError):
        CourierCreate(name=name, phone="+994501112233")


@pytest.mark.parametrize("phone", ["", "   ", "12"])
def test_create_rejects_blank_or_too_short_phone(phone) -> None:
    with pytest.raises(ValidationError):
        CourierCreate(name="Ali", phone=phone)


def test_create_accepts_name_at_120_chars_and_rejects_121() -> None:
    CourierCreate(name="a" * 120, phone="+994501112233")

    with pytest.raises(ValidationError):
        CourierCreate(name="a" * 121, phone="+994501112233")


def test_create_accepts_phone_at_40_chars_and_rejects_41() -> None:
    CourierCreate(name="Ali", phone="1" * 40)

    with pytest.raises(ValidationError):
        CourierCreate(name="Ali", phone="1" * 41)


def test_update_active_requires_is_active() -> None:
    assert CourierUpdateActive(is_active=False).is_active is False

    with pytest.raises(ValidationError):
        CourierUpdateActive()


def test_out_is_built_from_a_courier_dto() -> None:
    dto = CourierDTO(
        id=uuid4(),
        name="Ali",
        phone="+994501112233",
        is_active=True,
        created_at=datetime.now(UTC),
    )

    out = CourierOut.model_validate(dto)

    assert out.model_dump() == {
        "id": dto.id,
        "name": "Ali",
        "phone": "+994501112233",
        "is_active": True,
        "created_at": dto.created_at,
    }

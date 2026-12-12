"""Request and response schemas for the orders API (Prompt 2C)."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# The seven statuses allowed by migration 002's CHECK constraint (used to validate filters).
OrderStatusName = Literal[
    "CREATED", "ASSIGNED", "PICKED_UP", "IN_TRANSIT", "DELIVERED", "FAILED", "CANCELLED"
]


class OrderCreate(BaseModel):
    """Body of POST /orders. Whitespace is stripped before the length checks."""

    model_config = ConfigDict(str_strip_whitespace=True)

    recipient_name: str = Field(min_length=1, max_length=300)
    pickup_address: str = Field(min_length=1, max_length=300)
    dropoff_address: str = Field(min_length=1, max_length=300)


class OrderOut(BaseModel):
    """Full internal order as returned by GET /orders/{id}; built from an OrderDTO.

    Never use this for the public tracking endpoint: it contains private fields.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reference: str
    recipient_name: str
    pickup_address: str
    dropoff_address: str
    status: str
    courier_id: UUID | None
    delivery_attempts: int
    version: int
    created_at: datetime
    updated_at: datetime

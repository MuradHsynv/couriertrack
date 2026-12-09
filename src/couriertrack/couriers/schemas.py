"""Request and response schemas for the couriers API (Prompt 2B)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CourierCreate(BaseModel):
    """Body of POST /couriers. Whitespace is stripped before the length checks."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=3, max_length=40)


class CourierUpdateActive(BaseModel):
    """Body of PATCH /couriers/{id}."""

    is_active: bool


class CourierOut(BaseModel):
    """Courier as returned by the API; built from a CourierDTO."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    phone: str
    is_active: bool
    created_at: datetime

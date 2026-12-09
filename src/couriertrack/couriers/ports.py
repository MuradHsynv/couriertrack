from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class CourierDTO:
    id: UUID
    name: str
    phone: str
    is_active: bool
    created_at: datetime


class CouriersPort(Protocol):
    def get_for_update(self, courier_id: UUID) -> CourierDTO | None: ...


class ActiveOrderCounter(Protocol):
    def count_active_orders(self, courier_id: UUID) -> int: ...

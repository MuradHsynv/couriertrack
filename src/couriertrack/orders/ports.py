from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID


@dataclass(frozen=True)
class OrderDTO:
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


class OrdersPort(Protocol):
    def get(self, order_id: UUID) -> OrderDTO | None: ...

    def get_by_reference(self, reference: str) -> OrderDTO | None: ...

    def update_if_version(
        self, order_id: UUID, expected_version: int, changes: dict[str, Any]
    ) -> int: ...

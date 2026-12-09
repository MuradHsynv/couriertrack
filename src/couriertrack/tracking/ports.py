from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from couriertrack.orders.ports import OrderDTO


@dataclass(frozen=True)
class HistoryEventDTO:
    id: int
    order_id: UUID
    from_status: str | None
    to_status: str
    actor: str
    note: str | None
    created_at: datetime


class HistoryPort(Protocol):
    def append(
        self,
        order_id: UUID,
        from_status: str | None,
        to_status: str,
        actor: str,
        note: str | None = None,
    ) -> None: ...

    def list_by_order(self, order_id: UUID) -> list[HistoryEventDTO]: ...


class StatusEnginePort(Protocol):
    def change_status(
        self,
        order_id: UUID,
        to_status: str,
        actor: str,
        note: str | None = None,
        expected_version: int | None = None,
        courier_id: UUID | None = None,
    ) -> OrderDTO: ...

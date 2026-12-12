"""Order use cases (R2-S5). This is the transaction boundary for creating orders.

Rules: repositories only flush(); this service commits once (playbook section 6.3).
orders/ never changes an order's status - only tracking/engine.py does (section 4.1).
"""

import secrets
from collections.abc import Callable
from uuid import UUID

from sqlalchemy.orm import Session

from couriertrack.orders.ports import OrderDTO
from couriertrack.orders.repository import DuplicateReference, OrdersRepository
from couriertrack.shared.errors import OrderNotFound
from couriertrack.tracking.ports import HistoryPort

# 32 characters: digits 2-9 and A-Z without I and O, so 0/O and 1/I can't be confused.
REFERENCE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
REFERENCE_LENGTH = 6
MAX_REFERENCE_ATTEMPTS = 5


def generate_reference() -> str:
    """Public tracking code, e.g. CT-7KQ2MX (32**6, about 1.07 billion combinations)."""
    return "CT-" + "".join(secrets.choice(REFERENCE_ALPHABET) for _ in range(REFERENCE_LENGTH))


class ReferenceGenerationError(RuntimeError):
    """No free reference after MAX_REFERENCE_ATTEMPTS tries (practically impossible)."""


class OrderService:
    def __init__(
        self,
        session: Session,
        repository: OrdersRepository,
        history: HistoryPort,
        new_reference: Callable[[], str] = generate_reference,
    ) -> None:
        self._session = session
        self._repository = repository
        self._history = history
        self._new_reference = new_reference

    def create_order(
        self, recipient_name: str, pickup_address: str, dropoff_address: str, actor: str
    ) -> OrderDTO:
        """Create a CREATED order and its first history event in one transaction (BR-7)."""
        for _ in range(MAX_REFERENCE_ATTEMPTS):
            try:
                order = self._repository.add(
                    reference=self._new_reference(),
                    recipient_name=recipient_name,
                    pickup_address=pickup_address,
                    dropoff_address=dropoff_address,
                )
                break
            except DuplicateReference:
                continue
        else:
            raise ReferenceGenerationError(
                f"no unique reference after {MAX_REFERENCE_ATTEMPTS} attempts"
            )

        self._history.append(order.id, None, "CREATED", actor, "order created")
        self._session.commit()
        return order

    def get_order(self, order_id: UUID) -> OrderDTO:
        order = self._repository.get(order_id)
        if order is None:
            raise OrderNotFound(str(order_id))
        return order

    def list_orders(
        self,
        status: str | None = None,
        courier_id: UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[OrderDTO]:
        return self._repository.list_orders(
            status=status, courier_id=courier_id, limit=limit, offset=offset
        )

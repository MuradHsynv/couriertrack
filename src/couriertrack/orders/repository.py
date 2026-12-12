"""Data access for orders. Implements OrdersPort and ActiveOrderCounter.

Rule from playbook section 6.3: repositories share the request's Session and
only flush (or execute) - never commit(); the use case owns the transaction.
Rule from section 4.1: only tracking/engine.py may call update_if_version().
"""

from typing import Any
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from couriertrack.orders.models import Order
from couriertrack.orders.ports import OrderDTO
from couriertrack.shared.config import ACTIVE_ORDER_STATUSES

# The only columns a status change may touch; version and updated_at are set here.
UPDATABLE_FIELDS = frozenset({"status", "courier_id", "delivery_attempts"})
REFERENCE_CONSTRAINT = "uq_orders_reference"  # named in migration 002


class DuplicateReference(Exception):
    """The public reference is already used by another order."""


def _to_dto(order: Order) -> OrderDTO:
    return OrderDTO(
        id=order.id,
        reference=order.reference,
        recipient_name=order.recipient_name,
        pickup_address=order.pickup_address,
        dropoff_address=order.dropoff_address,
        status=order.status,
        courier_id=order.courier_id,
        delivery_attempts=order.delivery_attempts,
        version=order.version,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


class OrdersRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _fetch_one(self, *conditions) -> OrderDTO | None:
        # populate_existing re-reads the row even if this Session cached it earlier,
        # because update_if_version() changes rows behind the identity map's back.
        stmt = select(Order).where(*conditions).execution_options(populate_existing=True)
        order = self._session.scalars(stmt).one_or_none()
        return _to_dto(order) if order else None

    def add(
        self, reference: str, recipient_name: str, pickup_address: str, dropoff_address: str
    ) -> OrderDTO:
        """Insert a new CREATED order; raise DuplicateReference if the reference is taken.

        The INSERT runs inside a SAVEPOINT, so a reference clash only undoes this
        insert and the caller's transaction stays usable for a retry.
        """
        order = Order(
            reference=reference,
            recipient_name=recipient_name,
            pickup_address=pickup_address,
            dropoff_address=dropoff_address,
        )
        try:
            with self._session.begin_nested():
                self._session.add(order)
                self._session.flush()
        except IntegrityError as exc:
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if constraint == REFERENCE_CONSTRAINT:
                raise DuplicateReference(reference) from exc
            raise
        return _to_dto(order)

    def get(self, order_id: UUID) -> OrderDTO | None:
        return self._fetch_one(Order.id == order_id)

    def list_orders(
        self,
        status: str | None = None,
        courier_id: UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[OrderDTO]:
        """Newest first; id breaks ties so pages never overlap."""
        stmt = select(Order).order_by(Order.created_at.desc(), Order.id)
        if status is not None:
            stmt = stmt.where(Order.status == status)
        if courier_id is not None:
            stmt = stmt.where(Order.courier_id == courier_id)
        stmt = stmt.limit(limit).offset(offset).execution_options(populate_existing=True)
        return [_to_dto(o) for o in self._session.scalars(stmt)]

    def get_by_reference(self, reference: str) -> OrderDTO | None:
        return self._fetch_one(Order.reference == reference)

    def update_if_version(
        self, order_id: UUID, expected_version: int, changes: dict[str, Any]
    ) -> int:
        """Optimistic lock (BR-9): apply `changes` only if the row still has `expected_version`.

        Runs one atomic statement:
            UPDATE orders SET ..., version = version + 1, updated_at = now()
            WHERE id = :id AND version = :expected
        and returns the number of rows updated: 1 on success, 0 if another
        transaction changed the order first (the engine turns 0 into 409).
        """
        unknown = set(changes) - UPDATABLE_FIELDS
        if unknown:
            raise ValueError(f"update_if_version cannot change: {', '.join(sorted(unknown))}")
        stmt = (
            update(Order)
            .where(Order.id == order_id, Order.version == expected_version)
            .values(**changes, version=Order.version + 1, updated_at=func.now())
            .execution_options(synchronize_session=False)
        )
        return self._session.execute(stmt).rowcount

    def count_active_orders(self, courier_id: UUID) -> int:
        """Orders the courier is still responsible for, FAILED included (BR-5, BR-6)."""
        stmt = (
            select(func.count())
            .select_from(Order)
            .where(Order.courier_id == courier_id, Order.status.in_(ACTIVE_ORDER_STATUSES))
        )
        return self._session.scalar(stmt)

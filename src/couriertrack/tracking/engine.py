"""Transactional order status engine (sole writer of orders.status).

Enforces BR-1 through BR-10, optimistic locking (orders.version), pessimistic
courier row locking (SELECT ... FOR UPDATE via CouriersPort), and atomic
append-only status history writes.

Playbook sections 3.3, 6.3, and 9.3 (owner: Royal, R3).
"""

from typing import Any, cast
from uuid import UUID

from sqlalchemy.orm import Session

from couriertrack.couriers.ports import ActiveOrderCounter, CouriersPort
from couriertrack.orders.ports import OrderDTO, OrdersPort
from couriertrack.shared.config import settings
from couriertrack.shared.errors import (
    AppError,
    CourierAtCapacity,
    CourierInactive,
    CourierNotFound,
    DomainValidationError,
    InvalidTransition,
    MaxAttemptsReached,
    OrderNotFound,
    VersionConflict,
)
from couriertrack.shared.logging import get_logger
from couriertrack.tracking.ports import HistoryPort
from couriertrack.tracking.transitions import OrderStatus, is_allowed

logger = get_logger("couriertrack.tracking.engine")

MAX_NOTE_LENGTH = 500


class StatusEngine:
    def __init__(
        self,
        session: Session,
        orders_port: OrdersPort | None = None,
        couriers_port: CouriersPort | None = None,
        active_counter: ActiveOrderCounter | None = None,
        history_port: HistoryPort | None = None,
        *,
        orders: OrdersPort | None = None,
        couriers: CouriersPort | None = None,
        history: HistoryPort | None = None,
    ) -> None:
        resolved_orders = orders_port if orders_port is not None else orders
        resolved_couriers = couriers_port if couriers_port is not None else couriers
        resolved_history = history_port if history_port is not None else history
        resolved_counter = (
            active_counter
            if active_counter is not None
            else cast(ActiveOrderCounter | None, resolved_orders)
        )
        if (
            resolved_orders is None
            or resolved_couriers is None
            or resolved_history is None
            or resolved_counter is None
        ):
            raise TypeError(
                "StatusEngine requires orders/orders_port, couriers/couriers_port, "
                "and history/history_port."
            )
        self._session = session
        self._orders_port = resolved_orders
        self._couriers_port = resolved_couriers
        self._active_counter = resolved_counter
        self._history_port = resolved_history

    def change_status(
        self,
        order_id: UUID,
        to_status: str,
        actor: str,
        note: str | None = None,
        expected_version: int | None = None,
        courier_id: UUID | None = None,
    ) -> OrderDTO:
        try:
            # Step 0: Validate target status and optional note length.
            try:
                target_status = OrderStatus(to_status)
            except ValueError as exc:
                raise DomainValidationError(
                    f"Invalid target status '{to_status}'.",
                    details={"to_status": to_status},
                ) from exc

            if note is not None and len(note) > MAX_NOTE_LENGTH:
                raise DomainValidationError(
                    f"Note must be at most {MAX_NOTE_LENGTH} characters.",
                    details={"max_length": MAX_NOTE_LENGTH},
                )

            # Step 1: Load existing order.
            order = self._orders_port.get(order_id)
            if order is None:
                raise OrderNotFound(str(order_id))

            # Step 2: Enforce caller-supplied expected_version (BR-9).
            if expected_version is not None and expected_version != order.version:
                raise VersionConflict(str(order.id))

            # Step 3: Validate legal state transition (BR-1 through BR-4).
            if not is_allowed(order.status, target_status.value):
                logger.warning(
                    "transition_rejected",
                    order_id=str(order.id),
                    from_status=order.status,
                    to_status=target_status.value,
                )
                raise InvalidTransition(order.status, target_status.value)

            # Step 4: Enforce courier capacity/activity (BR-5) and retry cap (BR-8).
            if target_status == OrderStatus.ASSIGNED:
                if courier_id is None:
                    raise DomainValidationError(
                        "courier_id is required when assigning an order.",
                        details={"field": "courier_id"},
                    )
                courier = self._couriers_port.get_for_update(courier_id)
                if courier is None:
                    raise CourierNotFound(str(courier_id))
                if not courier.is_active:
                    raise CourierInactive(str(courier.id))
                active_orders = self._active_counter.count_active_orders(courier.id)
                if active_orders >= settings.MAX_ACTIVE_ORDERS:
                    raise CourierAtCapacity(str(courier.id), settings.MAX_ACTIVE_ORDERS)

            if order.status == OrderStatus.FAILED and target_status == OrderStatus.IN_TRANSIT:
                if order.delivery_attempts >= settings.MAX_ATTEMPTS:
                    raise MaxAttemptsReached(str(order.id), settings.MAX_ATTEMPTS)

            # Step 5: Build state mutations (BR-8, BR-10).
            changes: dict[str, Any] = {"status": target_status.value}
            if target_status == OrderStatus.ASSIGNED:
                changes["courier_id"] = courier_id
            elif target_status in {OrderStatus.CREATED, OrderStatus.CANCELLED}:
                changes["courier_id"] = None
            elif target_status == OrderStatus.FAILED:
                changes["delivery_attempts"] = order.delivery_attempts + 1

            # Step 6: Conditional optimistic-lock update (BR-9).
            updated_rows = self._orders_port.update_if_version(order.id, order.version, changes)
            if updated_rows == 0:
                raise VersionConflict(str(order.id))

            # Step 7: Append immutable history and commit atomically (BR-7).
            self._history_port.append(
                order.id,
                order.status,
                target_status.value,
                actor,
                note,
            )
            self._session.commit()

            updated_order = self._orders_port.get(order.id)
            if updated_order is None:
                raise OrderNotFound(str(order.id))

            logger.info(
                "status_changed",
                order_id=str(order.id),
                from_status=order.status,
                to_status=target_status.value,
                version=updated_order.version,
            )
            return updated_order
        except AppError:
            self._session.rollback()
            raise
        except Exception:
            self._session.rollback()
            raise

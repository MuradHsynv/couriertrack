from typing import Any


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class OrderNotFound(AppError):
    def __init__(self, identifier: str) -> None:
        super().__init__(
            code="ORDER_NOT_FOUND",
            message=f"Order '{identifier}' was not found.",
            status_code=404,
        )


class CourierNotFound(AppError):
    def __init__(self, identifier: str) -> None:
        super().__init__(
            code="COURIER_NOT_FOUND",
            message=f"Courier '{identifier}' was not found.",
            status_code=404,
        )


class InvalidTransition(AppError):
    def __init__(self, from_status: str, to_status: str) -> None:
        super().__init__(
            code="INVALID_TRANSITION",
            message=f"Cannot transition order from '{from_status}' to '{to_status}'.",
            status_code=409,
            details={"from_status": from_status, "to_status": to_status},
        )


class CourierInactive(AppError):
    def __init__(self, courier_id: str) -> None:
        super().__init__(
            code="COURIER_INACTIVE",
            message=f"Courier '{courier_id}' is inactive and cannot accept orders.",
            status_code=409,
        )


class CourierAtCapacity(AppError):
    def __init__(self, courier_id: str, limit: int) -> None:
        super().__init__(
            code="COURIER_AT_CAPACITY",
            message=f"Courier '{courier_id}' has reached the active order limit ({limit}).",
            status_code=409,
            details={"limit": limit},
        )


class CourierHasActiveOrders(AppError):
    def __init__(self, courier_id: str, active_count: int) -> None:
        super().__init__(
            code="COURIER_HAS_ACTIVE_ORDERS",
            message=f"Courier '{courier_id}' still has {active_count} active order(s).",
            status_code=409,
            details={"active_orders": active_count},
        )


class MaxAttemptsReached(AppError):
    def __init__(self, order_id: str, max_attempts: int) -> None:
        super().__init__(
            code="MAX_ATTEMPTS_REACHED",
            message=(
                f"Order '{order_id}' has reached the maximum delivery attempts ({max_attempts})."
            ),
            status_code=409,
            details={"max_attempts": max_attempts},
        )


class VersionConflict(AppError):
    def __init__(self, order_id: str) -> None:
        super().__init__(
            code="VERSION_CONFLICT",
            message=f"Order '{order_id}' was modified concurrently; retry with latest version.",
            status_code=409,
        )


class DomainValidationError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=422,
            details=details,
        )

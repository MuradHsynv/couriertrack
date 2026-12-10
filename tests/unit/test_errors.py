"""Unit tests for the domain exception hierarchy and FastAPI error envelopes."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from couriertrack.main import create_app
from couriertrack.shared.errors import (
    AppError,
    CourierAtCapacity,
    CourierHasActiveOrders,
    CourierInactive,
    CourierNotFound,
    DomainValidationError,
    InvalidTransition,
    MaxAttemptsReached,
    OrderNotFound,
    VersionConflict,
)


@pytest.mark.parametrize(
    ("exc", "expected_status", "expected_code", "expected_details"),
    [
        (OrderNotFound("CT-1001"), 404, "ORDER_NOT_FOUND", {}),
        (CourierNotFound("c-1"), 404, "COURIER_NOT_FOUND", {}),
        (CourierInactive("c-1"), 409, "COURIER_INACTIVE", {}),
        (CourierAtCapacity("c-1", 5), 409, "COURIER_AT_CAPACITY", {"limit": 5}),
        (CourierHasActiveOrders("c-1", 2), 409, "COURIER_HAS_ACTIVE_ORDERS", {"active_orders": 2}),
        (
            InvalidTransition("CREATED", "DELIVERED"),
            409,
            "INVALID_TRANSITION",
            {"from_status": "CREATED", "to_status": "DELIVERED"},
        ),
        (MaxAttemptsReached("CT-1001", 3), 409, "MAX_ATTEMPTS_REACHED", {"max_attempts": 3}),
        (VersionConflict("CT-1001"), 409, "VERSION_CONFLICT", {}),
        (
            DomainValidationError("Invalid field", details={"field": "status"}),
            422,
            "VALIDATION_ERROR",
            {"field": "status"},
        ),
    ],
)
def test_app_errors_serialize_to_uniform_http_envelope(
    exc: AppError,
    expected_status: int,
    expected_code: str,
    expected_details: dict[str, object],
) -> None:
    app: FastAPI = create_app()

    @app.get("/raise")
    def raise_error() -> None:
        raise exc

    client = TestClient(app)
    response = client.get("/raise")
    assert response.status_code == expected_status
    assert response.json() == {
        "error": {
            "code": expected_code,
            "message": exc.message,
            "details": expected_details,
        }
    }


def test_request_validation_error_strips_raw_input_values() -> None:
    app: FastAPI = create_app()

    class SecretBody(BaseModel):
        phone: int

    @app.post("/items")
    def create_item(body: SecretBody) -> dict[str, int]:
        return {"phone": body.phone}

    client = TestClient(app)
    response = client.post("/items", json={"phone": "secret-raw-pii-value"})
    assert response.status_code == 422
    payload = response.json()
    assert payload["error"]["code"] == "VALIDATION_ERROR"
    assert "secret-raw-pii-value" not in str(payload)

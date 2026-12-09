from unittest.mock import MagicMock, patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError

from couriertrack.main import app, create_app
from couriertrack.shared.dependencies import get_actor, get_db
from couriertrack.shared.errors import (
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


def test_not_found_returns_uniform_error_envelope() -> None:
    client = TestClient(app)
    response = client.get("/does-not-exist", headers={"X-Actor": "dispatcher:ayaz"})
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert "X-Request-ID" in response.headers


def test_health_endpoint_returns_ok_when_db_reachable() -> None:
    client = TestClient(app)
    mock_conn = MagicMock()
    mock_cm = MagicMock()
    mock_cm.__enter__.return_value = mock_conn
    mock_cm.__exit__.return_value = False

    with patch("couriertrack.main.engine.connect", return_value=mock_cm):
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}
    assert mock_conn.execute.call_count == 2


def test_health_endpoint_returns_503_when_db_unreachable() -> None:
    client = TestClient(app)
    with patch(
        "couriertrack.main.engine.connect",
        side_effect=OperationalError("SELECT 1", {}, Exception("db down")),
    ):
        response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "down"}


def test_domain_errors_and_validation_envelopes() -> None:
    test_app: FastAPI = create_app()

    class Payload(BaseModel):
        count: int

    @test_app.post("/test/validate")
    def validate_route(body: Payload, actor: str = Depends(get_actor)) -> dict[str, object]:
        return {"count": body.count, "actor": actor}

    @test_app.get("/test/domain-error")
    def domain_error_route() -> None:
        raise InvalidTransition("CREATED", "DELIVERED")

    client = TestClient(test_app)

    bad_req = client.post("/test/validate", json={"count": "not-an-int"})
    assert bad_req.status_code == 422
    assert bad_req.json()["error"]["code"] == "VALIDATION_ERROR"

    conflict = client.get("/test/domain-error")
    assert conflict.status_code == 409
    assert conflict.json()["error"] == {
        "code": "INVALID_TRANSITION",
        "message": "Cannot transition order from 'CREATED' to 'DELIVERED'.",
        "details": {"from_status": "CREATED", "to_status": "DELIVERED"},
    }

    errors = [
        OrderNotFound("ORD-1"),
        CourierNotFound("CRR-1"),
        CourierInactive("CRR-1"),
        CourierAtCapacity("CRR-1", 5),
        CourierHasActiveOrders("CRR-1", 2),
        MaxAttemptsReached("ORD-1", 3),
        VersionConflict("ORD-1"),
        DomainValidationError("Bad input"),
    ]
    assert all(err.status_code in {404, 409, 422} for err in errors)
    db_gen = get_db()
    assert db_gen is not None

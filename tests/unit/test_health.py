from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from couriertrack.main import app


def test_not_found_returns_uniform_error_envelope() -> None:
    client = TestClient(app)
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert "X-Request-ID" in response.headers


def test_health_endpoint_returns_ok_with_live_db() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_health_endpoint_returns_503_when_db_unreachable() -> None:
    client = TestClient(app)
    with patch(
        "couriertrack.main.engine.connect",
        side_effect=OperationalError("SELECT 1", {}, Exception("db down")),
    ):
        response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "down"}

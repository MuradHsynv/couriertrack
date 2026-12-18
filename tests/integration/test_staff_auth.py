from datetime import UTC, datetime, timedelta

import pytest
from pydantic import SecretStr
from sqlalchemy import select, update

from couriertrack import staff_cli
from couriertrack.shared.auth import NewAccount, create_account
from couriertrack.shared.config import settings
from couriertrack.shared.identity import LoginSession, Staff, digest, throttle

PASSWORD = "test-only-example-passphrase"
HEADERS = {"X-CT-Request": "1", "X-Actor": "admin:fake"}


@pytest.fixture
def secured(client, monkeypatch):
    monkeypatch.setattr(settings, "REQUIRE_AUTH", True)
    return client


def login(client, name):
    return client.post("/auth/login", headers=HEADERS, json={"login": name, "password": PASSWORD})


def account(db, name, role="dispatcher", courier_id=None):
    return create_account(
        db, NewAccount(login=name, password=SecretStr(PASSWORD), role=role, courier_id=courier_id)
    )


def test_staff_routes_deny_anonymous_and_keep_tracking_public(secured, insert_order):
    order = insert_order(reference="CT-AUTH00")
    for path in ("/orders", "/couriers", "/operations/stops", f"/orders/{order}/history"):
        assert secured.get(path, headers=HEADERS).status_code == 401
    assert secured.post(f"/orders/{order}/assign", json={}, headers=HEADERS).status_code == 401
    assert secured.get("/track/CT-AUTH00").status_code == 200
    assert secured.get("/auth/me").status_code == 401


def test_identity_is_verified_and_session_revokes(secured, session):
    user = account(session, "operator")
    response = login(secured, "OPERATOR")
    assert response.status_code == 200
    assert PASSWORD not in response.text and "password_hash" not in response.text
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=strict" in response.headers["set-cookie"]
    raw = secured.cookies["ct_session"]
    assert session.get(LoginSession, digest(raw)).staff_id == user.id
    assert session.get(LoginSession, raw) is None
    assert secured.get("/auth/users").status_code == 403
    assert secured.post("/orders", json={}).status_code == 403
    created = secured.post(
        "/orders",
        headers=HEADERS,
        json={"recipient_name": "Test", "pickup_address": "A", "dropoff_address": "B"},
    ).json()
    history = secured.get(f"/orders/{created['id']}/history").json()
    assert history[0]["actor"] == f"dispatcher:{user.id}"
    assert secured.post("/auth/logout", headers=HEADERS).status_code == 200
    secured.cookies.set("ct_session", raw)
    assert secured.get("/orders").status_code == 401


def test_admin_controls_and_expiration(secured, session, insert_courier):
    owner = account(session, "owner", "admin")
    assert login(secured, "owner").status_code == 200
    data = {"login": "driver", "role": "courier", "password": PASSWORD}
    assert secured.post("/auth/users", json=data, headers=HEADERS).status_code == 422
    data["courier_id"] = str(insert_courier())
    driver = secured.post("/auth/users", json=data, headers=HEADERS)
    assert driver.status_code == 201
    assert secured.post("/auth/users", json=data, headers=HEADERS).status_code == 409
    assert len(secured.get("/auth/users").json()) == 2
    assert (
        secured.patch(
            f"/auth/users/{owner.id}", json={"active": False}, headers=HEADERS
        ).status_code
        == 409
    )
    old = secured.cookies["ct_session"]
    secured.cookies.clear()
    assert login(secured, "driver").status_code == 200
    assert secured.get("/orders").status_code == 403
    assert secured.get("/couriers").status_code == 403
    driver_cookie = secured.cookies["ct_session"]
    secured.cookies.clear()
    secured.cookies.set("ct_session", old)
    path = "/auth/users/" + driver.json()["id"]
    assert secured.patch(path, json={"active": False}, headers=HEADERS).status_code == 200
    assert session.get(LoginSession, digest(driver_cookie)) is None
    assert login(secured, "driver").status_code == 401
    session.execute(update(LoginSession).values(expires=datetime.now(UTC) - timedelta(minutes=1)))
    assert secured.get("/auth/me").status_code == 401


def test_unauthorized_login_and_limits(secured, session):
    assert (
        secured.post("/auth/login", json={"login": "nobody", "password": PASSWORD}).status_code
        == 403
    )
    assert login(secured, "missing").status_code == 401
    assert session.scalar(select(Staff)) is None
    for _ in range(10):
        throttle(session, "limited", 10)
    assert login(secured, "limited").status_code == 429


def test_production_cannot_disable_secure_sessions(client, monkeypatch, session):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "REQUIRE_AUTH", False)
    assert client.get("/orders").status_code == 401
    account(session, "prod")
    assert "Secure" in login(client, "prod").headers["set-cookie"]


def test_bootstrap_and_operator_recovery(secured, session, monkeypatch):
    from contextlib import nullcontext

    monkeypatch.setattr(staff_cli, "SessionLocal", lambda: nullcontext(session))
    monkeypatch.setattr(staff_cli, "getpass", lambda _: PASSWORD)
    monkeypatch.setattr("sys.argv", ["staff_cli", "bootstrap", "owner"])
    staff_cli.main()
    with pytest.raises(SystemExit, match="Administrator exists"):
        staff_cli.main()
    assert login(secured, "owner").status_code == 200
    monkeypatch.setattr("sys.argv", ["staff_cli", "reset", "owner"])
    monkeypatch.setattr(staff_cli, "getpass", lambda _: PASSWORD + "changed")
    staff_cli.main()
    assert secured.get("/auth/me").status_code == 401
    assert login(secured, "owner").status_code == 401

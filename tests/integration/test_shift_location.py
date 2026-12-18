from datetime import UTC, datetime, timedelta

from pydantic import SecretStr
from sqlalchemy import select, update

from couriertrack.couriers.shifts import Shift
from couriertrack.shared.auth import NewAccount, create_account
from couriertrack.shared.config import settings

HEADERS = {"X-CT-Request": "1"}
PASSWORD = "synthetic-shift-passphrase"


def test_shift_access_freshness_retention_and_logout(client, session, insert_courier, monkeypatch):
    monkeypatch.setattr(settings, "REQUIRE_AUTH", True)
    courier = insert_courier()
    for login, role, cid in [("first", "courier", courier), ("operator", "dispatcher", None)]:
        create_account(
            session,
            NewAccount(login=login, password=SecretStr(PASSWORD), role=role, courier_id=cid),
        )

    def sign_in(name):
        client.cookies.clear()
        result = client.post(
            "/auth/login", json={"login": name, "password": PASSWORD}, headers=HEADERS
        )
        assert result.status_code == 200
        return client.cookies["ct_session"]

    def use(token):
        client.cookies.clear()
        client.cookies.set("ct_session", token)

    assert client.get("/operations/locations").status_code == 401
    staff = sign_in("operator")
    assert client.post("/shifts", headers=HEADERS).status_code == 403
    driver = sign_in("first")
    assert client.get("/operations/locations").status_code == 403
    assert client.get("/shifts/me").json() is None
    response = client.post("/shifts", headers=HEADERS)
    assert response.status_code == 201
    shift = response.json()
    assert shift["courier_id"] == str(courier)
    assert "session_digest" not in shift
    assert client.post("/shifts", headers=HEADERS).status_code == 409
    path = "/shifts/" + shift["id"]
    now = datetime.now(UTC)

    def send(delta=0, **changes):
        data = {"latitude": 40.4, "longitude": 49.8, "accuracy": 5}
        data["sampled_at"] = (now + timedelta(seconds=delta)).isoformat()
        return client.put(path + "/location", json={**data, **changes}, headers=HEADERS)

    assert send(latitude=100).status_code == 422
    assert send(courier_id=str(courier)).status_code == 422
    assert send(-3600).status_code == 422
    assert send(50).status_code == 422
    assert send().status_code == 200
    assert send(-1, latitude=12).json()["latitude"] == 40.4
    assert send(0, latitude=18).json()["latitude"] == 40.4
    use(staff)
    result = client.get("/operations/locations").json()
    assert result[0]["latitude"] == 40.4
    assert "session_digest" not in result[0]
    session.execute(update(Shift).values(sampled_at=now - timedelta(days=5)))
    assert client.get("/operations/locations").json()[0]["latitude"] is None
    use(driver)
    assert client.delete(path, headers=HEADERS).status_code == 200
    assert send().status_code == 404
    assert client.post("/shifts", headers=HEADERS).status_code == 201
    assert client.post("/auth/logout", headers=HEADERS).status_code == 200
    assert session.scalar(select(Shift)) is None

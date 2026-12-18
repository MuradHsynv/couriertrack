import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from pydantic import SecretStr
from sqlalchemy import select, update

from couriertrack.shared.auth import NewAccount, create_account
from couriertrack.shared.config import settings
from couriertrack.tracking.history import NotificationJob


def test_outbox_delivery_retry_and_privacy(client, session, monkeypatch):
    token = secrets.token_urlsafe(32)
    monkeypatch.setattr(settings, "NOTIFICATION_WORKER_TOKEN", SecretStr(token))
    headers = {"Authorization": "Bearer " + token}
    path = "/internal/v1/notifications"
    assert client.post(path + "/claim").status_code == 403
    assert client.get("/notifications").status_code == 401
    # Keep the test independent of other committed test events.
    session.execute(update(NotificationJob).values(state="sent"))
    data = {"recipient_name": "Private Name", "pickup_address": "Secret", "dropoff_address": "B"}
    order = client.post("/orders", json=data).json()
    client.post(f"/orders/{order['id']}/status", json={"to_status": "DELIVERED"})
    job = session.scalar(select(NotificationJob).where(NotificationJob.state == "queued"))
    event_id = job.event_id
    result = client.post(path + "/claim", headers=headers).json()
    assert result["event_id"] == event_id
    assert result["status"] == "CREATED"
    assert set(result) == {"event_id", "status", "at", "lease"}
    assert client.post(path + "/claim", headers=headers).json() is None
    receipt = f"{path}/{event_id}/receipt"

    def ack(lease, sent):
        return client.post(receipt, headers=headers, json={"lease": lease, "sent": sent})

    assert ack(str(uuid4()), True).status_code == 409
    assert ack(result["lease"], False).json()["state"] == "queued"
    job.available_at = datetime.now(UTC) - timedelta(minutes=1)
    session.flush()
    retry = client.post(path + "/claim", headers=headers).json()
    assert retry["lease"] != result["lease"]
    assert ack(result["lease"], True).status_code == 409
    assert ack(retry["lease"], True).json()["state"] == "sent"
    assert ack(retry["lease"], True).json()["state"] == "sent"
    assert client.get("/track/" + order["reference"]).json()["status"] == "CREATED"

    password = secrets.token_urlsafe(24)
    for login in ("alpha", "bravo"):
        create_account(
            session, NewAccount(login=login, role="dispatcher", password=SecretStr(password))
        )
        h = {"X-CT-Request": "1"}
        assert client.post(
            "/auth/login", headers=h, json={"login": login, "password": password}
        ).is_success
        row = client.get("/notifications?unread=true").json()[0]
        assert row["event_id"] == event_id and not row["read"]
        assert client.post(f"/notifications/{event_id}/read", headers=h).is_success
        assert client.get("/notifications").json()[0]["read"] is True

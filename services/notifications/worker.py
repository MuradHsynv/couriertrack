"""Isolated local mailbox consumer. No database credentials or customer contacts."""

import json
import os
import signal
import smtplib
import sys
import time
from email.message import EmailMessage
from http.client import HTTPConnection
from pathlib import Path
from threading import Event

heartbeat = Path("/tmp/ct-notification-health")  # noqa: S108
stop = Event()


def request(route: str, token: str, data: dict | None = None) -> dict | None:
    conn = HTTPConnection("api", 8000, timeout=10)
    try:
        conn.request(
            "POST",
            "/internal/v1/notifications/" + route,
            body=json.dumps(data) if data else None,
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Notification API returned {response.status}")
        return json.loads(response.read())
    finally:
        conn.close()


def send(job: dict) -> None:
    # Intentionally fixed to the private development sink. Never relay externally.
    message = EmailMessage()
    message["To"] = "dispatch@example.test"
    message["From"] = "couriertrack@example.test"
    message["Subject"] = f"Delivery update {job['event_id']} · {job['status']}"
    message["Message-ID"] = f"<couriertrack-{job['event_id']}@example.test>"
    message.set_content(f"Event {job['event_id']}\nStatus: {job['status']}\nRecorded: {job['at']}")
    with smtplib.SMTP("mailpit", 1025, timeout=10) as smtp:
        smtp.send_message(message)


def process_one(token: str) -> bool:
    job = request("claim", token)
    heartbeat.touch()
    if not job:
        return False
    try:
        send(job)
        sent = True
    except (OSError, smtplib.SMTPException) as exc:
        print(json.dumps({"event": "mail_failed", "reason": type(exc).__name__}))
        sent = False
    result = request(f"{job['event_id']}/receipt", token, {"lease": job["lease"], "sent": sent})
    print(json.dumps({"event_id": job["event_id"], "state": result["state"]}))
    return True


def main() -> None:
    if "--health" in sys.argv:
        raise SystemExit(
            0 if heartbeat.exists() and time.time() - heartbeat.stat().st_mtime < 60 else 1
        )
    token = os.environ["NOTIFICATION_WORKER_TOKEN"]
    if len(token) < 32:
        raise SystemExit("Configure a private worker credential of at least 32 characters.")
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    while not stop.is_set():
        try:
            if not process_one(token):
                stop.wait(3)
        except Exception as exc:
            print(json.dumps({"event": "consumer_error", "reason": type(exc).__name__}))
            stop.wait(5)


if __name__ == "__main__":
    main()

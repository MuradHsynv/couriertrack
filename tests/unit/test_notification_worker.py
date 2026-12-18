from unittest.mock import patch

from services.notifications import worker

JOB = {"event_id": 42, "status": "ASSIGNED", "lease": "test", "at": "test"}


def test_delivery_failure_reports_retry_without_logging_secrets(capsys):
    with (
        patch.object(worker, "request", side_effect=[JOB, {"state": "queued"}]) as request,
        patch.object(worker, "heartbeat"),
        patch.object(worker, "send", side_effect=OSError("private")),
    ):
        assert worker.process_one("private")
    assert request.call_args.args[2] == {"lease": "test", "sent": False}
    assert "private" not in capsys.readouterr().out


def test_email_has_stable_id_and_uses_only_local_sink():
    with patch.object(worker.smtplib, "SMTP") as smtp:
        worker.send(JOB)
    smtp.assert_called_once_with("mailpit", 1025, timeout=10)
    message = smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
    assert message["Message-ID"] == "<couriertrack-42@example.test>"
    assert message["To"] == "dispatch@example.test"


def test_idle_consumer_does_not_send():
    with (
        patch.object(worker, "request", return_value=None),
        patch.object(worker, "heartbeat"),
        patch.object(worker, "send") as send,
    ):
        assert not worker.process_one("test")
        send.assert_not_called()

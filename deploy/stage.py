"""Launch the isolated HTTPS rehearsal. Secrets never become command arguments."""

import os
import sys
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import quote


def ready() -> None:
    for path, expected in [("/health", 200), ("/orders", 401), ("/auth/me", 401)]:
        client = HTTPConnection("127.0.0.1", 8000, timeout=2)
        try:
            client.request("GET", path)
            if client.getresponse().status != expected:
                raise SystemExit("API health or staff access check failed")
        finally:
            client.close()


def main() -> None:
    action, *args = sys.argv[1:]
    if action == "check":
        ready()
        return
    secret = Path("/run/secrets/app_password").read_text().rstrip("\r\n")
    if len(secret) < 32 or "\n" in secret or "\r" in secret:
        raise SystemExit("Invalid application database credential")
    os.environ["DATABASE_URL"] = (
        f"postgresql+psycopg://courier_app:{quote(secret, safe='')}@db:5432/couriertrack"
    )
    from couriertrack.shared.config import settings

    if not (settings.APP_ENV == "production" and settings.auth_required and settings.secure_cookie):
        raise SystemExit("Secure staff sessions are mandatory in staging")
    if action == "serve":
        command = [
            "-m",
            "uvicorn",
            "couriertrack.main:app",
            "--host",
            "0.0.0.0",  # noqa: S104
            "--port",
            "8000",
            "--no-access-log",
        ]
    elif action == "migrate":
        command = ["-m", "alembic", "upgrade", "head"]
    elif action in {"bootstrap", "reset"} and len(args) == 1:
        command = ["-m", "couriertrack.staff_cli", action, args[0]]
    else:
        raise SystemExit("Use serve, migrate, check, bootstrap LOGIN or reset LOGIN")
    # Replace PID 1 with the same interpreter and an allowlisted module, without a shell.
    os.execv(sys.executable, [sys.executable, *command])  # noqa: S606


if __name__ == "__main__":
    main()

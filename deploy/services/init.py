"""Create local Compose credentials once. Never replace existing database passwords."""

import secrets
from pathlib import Path

keys = [
    "WORKER_KEY",
    "CT_INTERNAL_KEY",
    "IDENTITY_PASSWORD",
    "DELIVERY_PASSWORD",
    "LOCATION_PASSWORD",
    "NOTIFICATIONS_PASSWORD",
    "REPORTING_PASSWORD",
]

if __name__ == "__main__":
    with Path(".env.services").open("x", encoding="ascii") as output:
        for key in keys:
            output.write(f"{key}={secrets.token_hex(32)}\n")

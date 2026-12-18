"""Run periodically to physically purge stale locations during idle periods."""

from couriertrack.couriers.shifts import expire_points
from couriertrack.shared.db import SessionLocal

if __name__ == "__main__":
    with SessionLocal.begin() as db:
        expire_points(db)

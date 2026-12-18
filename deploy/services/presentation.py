"""One-time Baku presentation dataset for the local, isolated services deployment."""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

NAMESPACE = UUID("8f299bf2-a704-4f71-9aa2-01c4a4d08dc9")
COURIERS = (
    "Rəşad Əliyev",
    "Aysel Məmmədova",
    "Murad Həsənli",
    "Fidan Qasımova",
    "Elvin Rzayev",
    "Nigar Abdullayeva",
    "Tural İsmayılov",
    "Lalə Vəliyeva",
)
# Fictional recipients and approximate demonstration pins, not geocoded addresses.
RECIPIENTS = (
    "Leyla Səfərova",
    "Kənan Rəhimli",
    "Zəhra Məlikova",
    "Orxan Tağıyev",
    "Nərgiz Abbasova",
    "Emin Quliyev",
    "Ayan Ələkbərova",
    "Samir Hüseynov",
    "Xədicə Ağayeva",
    "Nicat Cəfərov",
    "Dəniz Rüstəmli",
    "Rauf Musayev",
    "Səbinə Kərimli",
    "Arif Bayramov",
    "Sevinc Hacıyeva",
    "Kamran Salmanlı",
    "Günel Babayeva",
    "Fuad Aslanov",
    "Nailə Sadiqova",
    "Aydın Qurbanlı",
    "Mələk Həsənova",
    "İlqar Əliyev",
    "Aytən Nəsirova",
    "Zaur Məmmədli",
)
HUBS = (
    ("28 Mall, Azadlıq prospekti", 40.37847, 49.84651),
    ("Port Baku, Neftçilər prospekti", 40.37465, 49.86204),
    ("Gənclik Mall, Fətəli xan Xoyski", 40.40057, 49.85265),
    ("Yasamal, İnşaatçılar prospekti", 40.38172, 49.81881),
    ("Ağ Şəhər, Mərkəzi bulvar", 40.37975, 49.88739),
    ("Nərimanov, Təbriz küçəsi", 40.39920, 49.87019),
)
STREETS = (
    ("Sahil, Nizami küçəsi 86", 40.37269, 49.84433),
    ("İçərişəhər, Kiçik Qala 42", 40.36693, 49.83327),
    ("Xətai, Xocalı prospekti 17", 40.38273, 49.87463),
    ("Yasamal, Hüseyn Cavid 33", 40.37557, 49.81280),
    ("Nəsimi, Səməd Vurğun 55", 40.38187, 49.83760),
    ("Gənclik, Atatürk prospekti 14", 40.40635, 49.84619),
    ("Ağ Şəhər, Yaşıl ada 8", 40.38280, 49.89310),
    ("Səbail, İstiqlaliyyət 27", 40.36675, 49.83134),
    ("Nərimanov, Ağa Nemətulla 61", 40.40463, 49.87175),
    ("Bayıl, Qurban Abbasov 9", 40.35171, 49.83470),
    ("Elmlər, Bəxtiyar Vahabzadə 12", 40.37402, 49.81014),
    ("Nəsimi, Bakıxanov küçəsi 21", 40.38816, 49.83914),
    ("Nizami, Qara Qarayev 30", 40.41829, 49.93405),
    ("Yasamal, Şərifzadə 152", 40.39012, 49.80240),
    ("Xətai, Yusif Səfərov 24", 40.38208, 49.86525),
    ("Sahil, Bülbül prospekti 18", 40.37488, 49.84614),
    ("Nərimanov, Həsənoğlu 6", 40.39978, 49.86233),
    ("Nəsimi, Rəşid Behbudov 72", 40.38295, 49.84389),
)
# Number of steps along the normal route, with two branches for exceptions.
ROUTE = ("CREATED", "ASSIGNED", "PICKED_UP", "IN_TRANSIT", "DELIVERED")
FAILED = (*ROUTE[:4], "FAILED")
RECOVERED = (*FAILED, "IN_TRANSIT", "DELIVERED")
CANCELLED = ("CREATED", "CANCELLED")
# Age in minutes, event sequence, courier index (if assigned).
RECENT = (
    (5, ROUTE[:4], 0),
    (6, ROUTE[:1], None),
    (8, ROUTE[:2], 1),
    (10, ROUTE[:3], 2),
    (14, ROUTE, 3),
    (17, FAILED, 0),
    (19, ROUTE[:4], 4),
    (20, ROUTE[:1], None),
    (23, ROUTE[:2], 5),
    (25, CANCELLED, None),
    (28, ROUTE[:3], 1),
    (31, ROUTE[:4], 0),
)


def reference(index):
    # Six characters from the application's unambiguous tracking alphabet.
    return "CT-BAK" + f"{index + 10:03o}".translate(str.maketrans("01234567", "23456789"))


def examples(now):
    for i, (minutes, route, courier) in enumerate(RECENT):
        start = now - timedelta(minutes=minutes)
        yield i, route, courier, start, timedelta(minutes=(minutes - 1) / len(route))

    # Prior calendar days, using Baku local time. A few second attempts succeeded.
    today = now.astimezone(ZoneInfo("Asia/Baku")).replace(hour=0, minute=0, second=0, microsecond=0)
    i = len(RECENT)
    for days, volume in enumerate((8, 5, 7, 6, 4, 6), 1):
        for slot in range(volume):
            start = today - timedelta(days=days) + timedelta(hours=9 + slot, minutes=(i * 13) % 51)
            route = CANCELLED if i % 11 == 0 else RECOVERED if i % 7 == 0 else ROUTE
            yield (
                i,
                route,
                None if route == CANCELLED else i % len(COURIERS),
                start,
                timedelta(minutes=11 + i % 8),
            )
            i += 1


def fixture_id(kind, index):
    return uuid5(NAMESPACE, f"{kind}-{index}")


def seed_delivery(db, now):
    from sqlalchemy import select, text

    from couriertrack.couriers.models import Courier
    from couriertrack.orders.models import Order
    from couriertrack.orders.stops import Stop
    from couriertrack.shared.config import settings
    from couriertrack.tracking.history import NotificationJob, StatusHistory
    from couriertrack.tracking.transitions import is_allowed

    db.execute(text("SELECT pg_advisory_xact_lock(86420931)"))
    if settings.MAX_ACTIVE_ORDERS < 3 or settings.MAX_ATTEMPTS < 2:
        raise RuntimeError("Presentation requires capacity of 3 and at least 2 delivery attempts.")
    examples_list = list(examples(now))
    ids = [fixture_id("order", i) for i, *_ in examples_list]
    existing = list(db.scalars(select(Order).where(Order.id.in_(ids))))
    if existing:
        if len(existing) != len(ids) or any(
            o.reference != reference(ids.index(o.id)) for o in existing
        ):
            raise RuntimeError("Partial or conflicting presentation data. No records changed.")
        return 0

    for index, name in enumerate(COURIERS):
        db.add(
            Courier(
                id=fixture_id("courier", index),
                name=name,
                phone=f"+994 00 555 01 {index + 1:02}",
                is_active=index != 7,
                created_at=now - timedelta(days=15 - index),
            )
        )
    db.flush()
    events = []
    for i, route, courier, start, step in examples_list:
        pickup = HUBS[(i + i // 6 * 2) % len(HUBS)]
        target = STREETS[i % len(STREETS)]
        order_id = ids[i]
        end = start + step * (len(route) - 1)
        db.add(
            Order(
                id=order_id,
                reference=reference(i),
                recipient_name=RECIPIENTS[i % len(RECIPIENTS)],
                pickup_address=pickup[0],
                dropoff_address=target[0],
                status=route[-1],
                courier_id=fixture_id("courier", courier) if courier is not None else None,
                delivery_attempts=route.count("FAILED"),
                version=len(route) - 1,
                created_at=start,
                updated_at=end,
            )
        )
        for kind, (_, lat, lng) in (("pickup", pickup), ("dropoff", target)):
            db.add(
                Stop(
                    order_id=order_id,
                    kind=kind,
                    latitude=lat,
                    longitude=lng,
                    revision=1,
                    updated_at=start,
                )
            )
        for j, status in enumerate(route):
            previous = route[j - 1] if j else None
            if previous and not is_allowed(previous, status):
                raise ValueError(f"Invalid fixture transition {previous} -> {status}")
            note = {
                "FAILED": "Alıcı ünvanda deyil. Yenidən çatdırılma tələb olunur.",
                "CANCELLED": "Sifariş göndərənin istəyi ilə ləğv edildi.",
            }.get(status)
            actor = (
                "Demo · Dispatch"
                if status in ("CREATED", "ASSIGNED", "CANCELLED")
                else "Demo · " + COURIERS[courier]
            )
            events.append(
                (
                    StatusHistory(
                        order_id=order_id,
                        from_status=previous,
                        to_status=status,
                        actor=actor,
                        note=note,
                        created_at=start + j * step,
                    ),
                    i < len(RECENT) and j == len(route) - 1,
                )
            )
    db.flush()
    # The inbox sorts by event ID. Only the latest event of each current parcel
    # enters the local outbox, avoiding a flood of historical notifications.
    for event, notify in sorted(events, key=lambda pair: pair[0].created_at):
        db.add(event)
        db.flush()
        if notify:
            db.add(NotificationJob(event_id=event.id))
    return len(ids)


def past_reports(db):
    """Reconstruct the six previous end-of-day totals from actual event times."""
    from sqlalchemy import text

    rows = db.execute(
        text("""
        WITH anchor AS (
            SELECT (created_at AT TIME ZONE 'Asia/Baku')::date + 1 AS day
            FROM orders WHERE id=:yesterday
        ), cutoffs AS (
            SELECT day - n AS day,
                   (day - n + 1)::timestamp AT TIME ZONE 'Asia/Baku'
                     - interval '1 microsecond' AS observed
            FROM anchor CROSS JOIN generate_series(1,6) n
        )
        SELECT day, observed, count(*) AS total,
            count(*) FILTER (WHERE to_status='DELIVERED') AS delivered,
            count(*) FILTER (WHERE to_status='FAILED') AS failed,
            count(*) FILTER (WHERE to_status='CANCELLED') AS cancelled
        FROM cutoffs CROSS JOIN LATERAL (
            SELECT DISTINCT ON (order_id) to_status
            FROM status_history WHERE created_at <= observed
            ORDER BY order_id, created_at DESC, id DESC
        ) AS latest
        GROUP BY day, observed ORDER BY day
    """),
        {"yesterday": fixture_id("order", len(RECENT))},
    )
    return [dict(row) for row in rows.mappings()]


def execute_local(role, apply, rows):
    from sqlalchemy import text

    from couriertrack.shared.db import SessionLocal, engine

    if (
        os.getenv("APP_ENV") != "development"
        or os.getenv("CT_ROLE") != role
        or engine.url.host != role + "-db"
    ):
        raise RuntimeError("Requires the local development service and its own database.")
    with SessionLocal() as db:
        if role == "delivery":
            inserted = seed_delivery(db, datetime.now(UTC).replace(microsecond=0))
            db.flush()
            result = {"inserted": inserted, "reports": past_reports(db)}
        elif role == "reporting":
            if len(rows) != 6:
                raise ValueError("Expected six daily reports.")
            result = {"inserted": 0}
            for row in rows:
                result["inserted"] += db.execute(
                    text("""
                    INSERT INTO reports(day,observed,total,delivered,failed,cancelled)
                    VALUES (:day,:observed,:total,:delivered,:failed,:cancelled)
                    ON CONFLICT (day) DO NOTHING
                """),
                    row,
                ).rowcount
        else:
            raise ValueError("Unknown service")
        if apply:
            db.commit()
        else:
            db.rollback()
        print(json.dumps(result, default=str))


def run_service(role, apply, rows):
    # Pass this file on stdin, without adding tools to the deployed runtime.
    # Only aggregate counts travel between delivery and reporting.
    args = [
        "docker",
        "compose",
        "--env-file",
        ".env.services",
        "-f",
        "docker-compose.services.yml",
        "exec",
        "-T",
        role,
        "python",
        "-",
        "--inside",
        role,
        "apply" if apply else "preview",
        json.dumps(rows),
    ]
    result = subprocess.run(  # noqa: S603
        args,
        input=Path(__file__).read_bytes(),
        stdout=subprocess.PIPE,
        check=True,
        cwd=Path(__file__).resolve().parents[2],
    )
    return json.loads(result.stdout)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--inside"] and __file__ == "<stdin>":
        execute_local(sys.argv[2], sys.argv[3] == "apply", json.loads(sys.argv[4]))
    elif sys.argv[1:] in (["--apply"], ["--preview"]):
        apply = sys.argv[1] == "--apply"
        result = run_service("delivery", apply, [])
        reports = run_service("reporting", apply, result["reports"])
        print(
            "Added" if apply else "Preview:",
            result["inserted"],
            "orders and",
            reports["inserted"],
            "historical snapshots.",
        )
    else:
        raise SystemExit("Pass --preview or --apply to seed local presentation data.")

from collections import Counter
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from deploy.services.presentation import (
    COURIERS,
    RECENT,
    RECOVERED,
    examples,
    fixture_id,
    reference,
)


def test_presentation_references_and_demo_scenarios():
    now = datetime(2026, 12, 18, 8, tzinfo=UTC)
    rows = list(examples(now))
    routes = {reference(i): route for i, route, *_ in rows}
    assert len(rows) == len(routes) == 48
    assert len({fixture_id("order", i) for i, *_ in rows}) == 48
    assert routes["CT-BAK235"] == ("CREATED",)
    assert routes["CT-BAK239"][-1] == "FAILED"
    assert routes["CT-BAK252"] == RECOVERED
    assert {route[-1] for _, route, *_ in rows[:10]} == set(RECOVERED) | {"CANCELLED"}
    active = Counter(c for _, r, c, *_ in rows if r[-1] not in {"DELIVERED", "CANCELLED"})
    assert active.total() == 10
    assert max(active.values()) <= 3
    assert len(COURIERS) - 1 not in active  # Last courier is inactive.


def test_midnight_does_not_create_future_events_or_shift_report_days():
    now = datetime(2026, 12, 17, 20, tzinfo=UTC)  # Midnight in Baku
    baku = ZoneInfo("Asia/Baku")
    volumes = Counter()
    for i, route, _, start, step in examples(now):
        end = start + step * (len(route) - 1)
        assert start <= end <= now
        if i >= len(RECENT):
            day = start.astimezone(baku).date()
            assert day == end.astimezone(baku).date()
            volumes[(now.astimezone(baku).date() - day).days] += 1
    assert volumes == {1: 8, 2: 5, 3: 7, 4: 6, 5: 4, 6: 6}

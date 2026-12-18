# codex/order-workspace-api

GET /operations/orders is an internal read model for the Orders screen.
Search by reference or recipient with q, filter by courier_id, status, start
and end (inclusive Baku creation dates), and page with offset and limit (1–100).
Ordering accepts newest, oldest or recipient with UUID as tie-breaker.
total counts all matching rows. status_counts includes all statuses for
the same filters before applying the selected status. Absent keys mean zero.
Counts and rows use separate read-committed queries, so refresh after a race.

Existing list and public tracking contracts are untouched. This route returns
private staff data. Keep it internal until staff authorization covers it.
No migration. Check with pytest tests/integration/test_order_workspace.py.
Codex assisted Ayaz with the projection, router registration, tests and notes.
Review pending.

Для защиты. Запрос без фильтра статуса даёт общие счётчики. Затем PostgreSQL
выбирает только нужную страницу. При выборе статуса счётчики остальных групп
остаются видны. Тесты проверяют поиск с символами процента, даты и страницы.

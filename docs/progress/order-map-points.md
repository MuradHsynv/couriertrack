# codex/order-map-points

Run alembic upgrade head. Migration 004 adds order_stops without rewriting
orders. Existing orders have no pins until verified. Do not downgrade after
placing real pins without a backup, since downgrade drops the new table.

GET /operations/stops accepts up to 100 repeated order_id parameters and
returns saved stops by order ID. PUT /orders/{order_id}/stops/{pickup|dropoff}
accepts latitude, longitude and expected_revision (zero for initial placement).
Refresh after STOP_CONFLICT. Closed orders reject corrections. The portal never
returns these coordinates. These are private staff routes. Restrict access
before any public release. This feature does not contact a map provider.

Check tests/integration/test_order_stops.py and the existing PostgreSQL suite.
Codex assisted Ayaz with the migration, API, wiring, tests and notes. Review pending.

Для защиты. Адрес может существовать без координат. Диспетчер ставит точку
на карте, а сервер хранит её отдельно от заказа. При одновременном редактировании
повторное сохранение старой версии вернёт 409. Изменение точки не меняет
статус посылки. Проверяем это по истории и публичному ответу.

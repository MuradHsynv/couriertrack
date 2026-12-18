# codex/shift-location-api

Depends on #37 and Alembic 006. A courier explicitly opens a shift with
POST /shifts and reads it via GET /shifts/me. Only that session can PUT
/shifts/{id}/location or DELETE /shifts/{id}. The server takes the courier
from the session. Changing a submitted courier ID is prohibited. The API
does not grant device permissions. Only a foreground client with explicit
user consent should send samples. Session revocation and shift end delete
the point. There is no historical position stream.

GET /operations/locations requires a real admin or dispatcher even in demo
mode. Replies contain server-linked courier IDs, timestamp, accuracy and
coordinates, never the session digest. Positions expire on the next read or
new shift after LOCATION_RETENTION_SECONDS (default 900). Idle databases can
retain an expired point until the next cleanup. Schedule the cleanup command
below in a private deployment before collecting real data. Review applicable
consent, backup, operator and retention obligations before enabling GPS.

```sh
docker compose exec -T api python -m couriertrack.couriers.cleanup_locations
```

Test against PostgreSQL with tests/integration/test_shift_location.py.
Downgrade removes current shift data. No new packages. Codex assisted Ayaz with
migration, controller, settings, cleanup, tests and notes. Human review pending.

Для защиты. Курьер начинает смену и сам разрешает передачу координат.
Хранится только последняя точка. Старые сообщения не перезаписывают новые.
Диспетчер получает положение, а публичный трекинг — нет. Завершение смены
или выход удаляет координаты.

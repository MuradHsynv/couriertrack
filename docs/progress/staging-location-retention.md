# codex/staging-location-retention

Run the existing location expiration transaction every minute on the private staging database network. A dedicated health check tracks the last successful commit. The API and cleanup process share the same retention setting.

Expired coordinates should also be cleared when nobody opens the map. Expired sessions must remove their shifts.

Requires #41 and #48 in the same checkout. The default point lifetime is 900 seconds, plus up to one minute between healthy sweeps. Monitor job health and apply a separate policy to backups.

## Operation

The cleanup process reuses the API image with no published port. On a
transaction failure the process exits for a restart. Its heartbeat is
written only after commit and is considered overdue after 150 seconds.
Check `docker compose -f docker-compose.staging.yml ps cleanup` and page an
operator for a failing or unhealthy service. Missed sweeps can extend the
physical lifetime. The read path still expires old samples. A deployment
must also cover logs, backups and any location data exported elsewhere.

## Verification

Tested three synthetic shifts in the HTTPS rehearsal. After startup the old point had four empty position fields, the fresh point retained all four, and the expired login had no shift. Health check, lint and formatting passed.

Codex assisted Ayaz with the service, launcher and documentation. Independent review pending.

## Для защиты

Отдельный процесс раз в минуту удаляет устаревшие координаты, даже если диспетчер не открывает карту. Свежие данные сохраняются, а после окончания сессии смена удаляется.

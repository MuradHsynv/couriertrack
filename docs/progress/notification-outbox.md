# codex/notification-outbox

Apply migration 007 after #41. HistoryRepository appends a notification job
per new event in the same transaction as the order and history. Existing
history is not backfilled. Staff inbox rows are paginated in groups of 25.
GET /notifications?unread=true excludes the signed-in operator's read items.
POST /notifications/{event_id}/read records an idempotent per-user receipt.
Only signed-in dispatchers and administrators can use the inbox.

Workers POST to /internal/v1/notifications/claim and send the lease and sent
flag to /internal/v1/notifications/{event_id}/receipt. Set a unique random
NOTIFICATION_WORKER_TOKEN with at least 32 characters, provided to both API
and consumer via secret injection. Leave unset to disable worker access.
Keep the contract on a trusted private network. Block /internal at external
ingress, including version aliases. Rotate the secret on redeploy.

Claims use PostgreSQL row locks with SKIP LOCKED. A claim expires after 90
seconds. Delivery failures back off exponentially. Five attempts lead to dead
state. Check that state in the inbox. Delivery is at least once, so use the
event ID as the provider deduplication key. No SMTP calls run in the order
transaction. The contract omits names, addresses, actors, notes and references.
Back up job and receipt data before downgrade. No new packages.

Codex assisted Ayaz with the migration, history adapter, routes, settings,
test and notes. Run tests/integration/test_notifications.py and the PostgreSQL
suite. Independent review is pending.

Для защиты. Запись уведомления создаётся вместе с историей. Если операция
не удалась, нет и сообщения. Если почта недоступна после сохранения, заказ
уже в базе, а сообщение можно отправить позже. Повторный ответ от старого
обработчика не перезапишет результат новой попытки.

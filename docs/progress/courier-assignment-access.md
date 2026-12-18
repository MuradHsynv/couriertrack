# codex/courier-assignment-access

Depends on the staff session PR. No new schema or package. GET /my-deliveries
uses the signed-in account's courier ID and returns active orders, including
failed attempts. Use completed=true for deliveries already completed and
limit/offset to page. POST /my-deliveries/{order_id}/status requires
X-CT-Request: 1, to_status, expected_version and a note for failed attempts.
The shared status engine owns every write. Dispatch-only fields and actions
are rejected. A foreign order produces the same response as a missing one.
Courier account access must be revoked separately from operational availability.

Codex assisted Ayaz with router integration, the self-service API, regression
tests and these notes. Human review is pending. Test with two courier IDs,
including retry and completion, using tests/integration/test_courier_access.py.

Для защиты. Сервер находит курьера по сессии, а не через параметр браузера.
Поэтому подстановка чужого номера не открывает чужие доставки. Перед каждым
изменением проверяются владелец и версия. Повторная попытка доставки использует
те же бизнес-правила, что и в кабинете диспетчера.

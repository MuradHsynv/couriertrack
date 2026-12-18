# codex/tracking-privacy

The request log records the matched template or an unmatched marker.
Disable duplicate Uvicorn access lines and keep lookup failures generic.
Return private, no-store and no-referrer on handled API responses.
The public success schema and unknown-code 404 error code are unchanged.
Separate proxies and error collectors need their own redaction configuration.
This change does not add staff authorization or rate limiting.

Exercise a known reference, an unknown one and an unmatched URL using
`pytest tests/integration/test_request_privacy.py`. Check headers, request ID,
log fields and error bodies. No migration or new dependency.
Codex assisted Ayaz with the middleware, logging, public handler and tests.
Human review pending.

Для защиты. Раньше в журнал попадал код посылки из адресной строки.
Теперь записывается шаблон маршрута. По идентификатору запроса всё ещё
можно найти ошибку. Тесты проверяют успешный поиск, ошибку и неизвестный путь.

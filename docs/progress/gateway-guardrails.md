# codex/gateway-guardrails

Deny the internal worker routes at both web aliases. Share a tracking request limit across both public paths, provide a clear retry message, restrict scripts to this origin and suppress raw paths in routine gateway errors.

The worker should only be reached over the private network. Staff operations should continue if automated lookups consume the public request budget.

Based on #45 with the UI gateway from #30. Use #31 for API-side privacy. The default budget is two requests per second per direct client address with a ten-request burst. Check shared NAT and trusted upstream proxy behavior before rollout.

The React page receives a script policy. The legacy demo has inline scripts
and remains a development-only surface. Error logs at the web gateway are
restricted to critical failures because routine messages include request paths.
Supply redacted status counters at the application or outer ingress. Run
`python tests/gateway_smoke.py` against a disposable local gateway only.

## Verification

Checked the built gateway on a separate port. Both internal URLs returned 404, both lookup paths shared the 429 limit, health stayed available and the synthetic tracking code was absent from web logs. All four Chrome tests for tracking, delivery, mobile and map behavior passed after making the script policy explicit.

Codex assisted Ayaz with the gateway configuration, tracking feedback, tests, CI and notes. Independent review pending.

## Для защиты

Веб-сервер закрывает внутренние маршруты почтового процесса и ограничивает частые запросы отслеживания. Оба адреса публичного API используют общий лимит. Остальные операции продолжают работать.

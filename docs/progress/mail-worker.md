# codex/mail-worker

Build a separate non-root Python worker with a health check, a local Mailpit inbox and CI image scan. Claims and receipts use the private versioned API. The worker receives no database credentials or customer address.

A mail failure must leave the order saved and the message available for retry.

Requires #43. Tested with #30 on isolated local ports. This is a local mail sink only. The worker provides at-least-once processing. A lost receipt after successful SMTP delivery can duplicate mail. No real email is sent.

## Local mailbox

Generate a random credential in the current shell, outside source control.
For example, in PowerShell run

```powershell
$env:NOTIFICATION_WORKER_TOKEN = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
docker compose -f docker-compose.yml -f docker-compose.mail.yml up -d --build
```

Open http://127.0.0.1:8025 after creating a test order. The local sink is
disposable. Do not enable this overlay for real recipients or expose the
inbox to the internet. Use the same two files for subsequent Compose commands.
To disable delivery, stop the notifications and mailpit services first, then
recreate the API with the base file and remove the credential from your shell.
Queued events persist. Credential rotation requires restarting both consumers
of the secret. After five unsuccessful attempts a job is marked dead.
Before connecting a real provider, require consent, provider idempotency,
encrypted transport, a retention policy and operational alerting.

## Verification

Ruff and formatting passed. 314 tests passed with 98.08% coverage of the application package. Started the opt-in services in Docker, stopped Mailpit, saved a sample order, saw the retry queued, restarted the sink and verified one message and a sent receipt.

Codex assisted Ayaz on the worker, CI, Compose, tests and documentation. Independent review pending.

## Для защиты

Отдельный процесс забирает события через внутренний API. Если тестовая почта недоступна, заказ сохраняется, а процесс повторяет отправку позже. У него нет пароля базы данных или адресов клиентов.

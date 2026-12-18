# codex/https-staging

Provide a standalone loopback-only TLS stack with mounted secrets, private PostgreSQL, a non-superuser database role, one migration step, read-only application containers and readiness checks that require anonymous access to be denied.

Requires #30, #31, #32, #33, #36, #38 and #47 combined. This UI branch by itself deliberately fails the secure API preflight. The smoke test requires the combined backend. No public deployment, public certificate issuance or registry publication.

## Rehearse on a trusted machine

1. Use a new Compose project and a fresh database volume. Create a private
   directory outside the repository. Restrict its permissions to the operator
   and the necessary container identities. Prepare four files there. Use two
   different, randomly generated printable, single-line secrets with at least
   32 characters in `postgres.txt` and `app.txt`. Place the certificate chain
   in `fullchain.pem` and corresponding server key in `privkey.pem`. The local
   test certificate needs an IP subject alternative name for 127.0.0.1. Do
   not install a test root on user machines or commit these files.
2. Use a clean shell and set `CT_SECRET_DIR` to the absolute directory path.
   Set `STAGE_PORT` to change the default 8443. Run the following from the
   project root. Use the staging file alone. The development file defines
   different database credentials, service names and HTTP behavior.

```text
docker compose -f docker-compose.staging.yml config --quiet
docker compose -f docker-compose.staging.yml build api frontend
docker compose -f docker-compose.staging.yml up -d --no-build --wait
docker compose -f docker-compose.staging.yml exec api python /opt/stage.py bootstrap owner
python tests/staging_smoke.py --port 8443 --ca PATH_TO_TEST_CA
```

3. Enter the first administrator password twice at the hidden prompts. Use
   `reset LOGIN` in place of `bootstrap owner` for authorized recovery.
   Check sign-in, a sample delivery, anonymous tracking and logout. Verify
   that the browser trusts the certificate before entering credentials.
   The smoke test validates the certificate separately with the supplied CA.
   Default sample data, email delivery and a public listener are all absent.
4. Stop the rehearsal using `docker compose -f docker-compose.staging.yml down`.
   This preserves the volume. Database initialization only runs on an empty
   volume. Rotation requires changing the actual role password and coordinating
   the mounted file change. Never delete a volume to rotate a secret.

## Before a live release

Keep a tested encrypted backup and a previous immutable release. Rehearse
schema compatibility before rolling back images. Restore into an isolated
database and validate the recovered state before switching traffic if the
schema cannot be rolled back safely. The application role owns its schema and
can migrate it. Split runtime and migration privileges before wider access.
Provide a managed certificate and renewal, a reviewed map provider, private
secret distribution, access monitoring and capacity tests. Verify the
location cleanup heartbeat. Choose trusted proxy handling based on the actual hosting
environment. Never add the local mailbox overlay here.

## Verification

Started the combined app from a new volume using an ephemeral certificate and external test secrets. Verified the certificate, 12 routes, private ports, migration success and the role flags. Bootstrapped an isolated administrator. Verified Secure, HttpOnly and SameSite=Strict cookies and a 401 on replay after logout. Lint and formatting passed.

Codex assisted Ayaz with the configuration, access checks, tests and notes. Independent review pending.

## Для защиты

Тестовое окружение работает по HTTPS с отдельными паролями вне репозитория. Веб-приложение запускается только после миграции и проверки, что анонимный пользователь не может получить заказы.

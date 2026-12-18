# codex/staff-sessions

Requires #33's migration 004, then alembic upgrade head (005). Keep #31's log
redaction and #30's private network when combining these PRs. Use a separate
database for staging. The old HTML demo has no login screen and is only for
development. Enable the protected UI only after its separate PR is integrated.

## Operator runbook

1. Set REQUIRE_AUTH=true in the local environment before starting Compose.
   For an external environment, set APP_ENV=production, require HTTPS and do
   not publish API or DB ports. Production always enforces authentication and
   Secure cookies. The default development and test modes remain unsecured
   for compatibility with the semester exercises. Never deploy those modes.
2. After migration, run `docker compose exec api python -m couriertrack.staff_cli bootstrap owner`
   once. Type a unique password twice at the hidden prompts. No default user.
3. POST /auth/login with login and password. Include X-CT-Request: 1 on
   state-changing requests. Browser clients must stay same-origin. Never allow
   arbitrary credentialed CORS. GET /auth/me returns the profile or 401.
4. Admins create staff with POST /auth/users, supplying login, password and
   role (admin, dispatcher or courier). Only the courier role needs courier_id.
   Use PATCH /auth/users/{id} with active false to revoke access and sessions.
   Staff access is separate from operational courier availability.
5. Revoke the current browser session with POST /auth/logout. An operator with
   server access can run `docker compose exec api python -m couriertrack.staff_cli reset LOGIN`
   after verifying the person's identity out of band. This revokes all existing
   sessions. This workflow provides operator-assisted recovery only.

## Verification and boundaries

Scrypt hashes use individual salts. The database stores session digests with
an eight-hour expiry. Login attempts share PostgreSQL counters (10 per login,
60 per source in five minutes, including successful attempts). Behind the
single gateway, the source limit may be shared. Configure trusted proxies
and independent edge limits before a multi-site rollout. No external identity
provider, email recovery or multi-factor login is included.

Run pytest tests/integration/test_staff_auth.py. Verify that staff routes,
map pins and order history deny anonymous access. The public tracking route
stays anonymous. Couriers cannot use dispatcher routes. Verify both URL
prefixes in the combined gateway deployment. Back up staff data before
downgrade, which removes login and session tables.
Codex assisted Ayaz with all files in this change. Review pending.

## Для защиты

Вход проверяет пароль на сервере. Браузер получает случайный ключ сессии,
а база хранит только его хеш. По ключу сервер определяет пользователя и
роль. Подмена X-Actor не меняет автора в истории. При выходе, блокировке
или смене пароля сессия отзывается. Проверяем доступ до и после выхода.

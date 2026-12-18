# codex/separate-docker-images

Web assets run on unprivileged Nginx. FastAPI retains the semester demo when
run from source. The shipping API image omits HTML. Only the web port is bound
to loopback. Old HTTP routes remain available and the gateway also maps
`/api/v1/` to the same handlers. PostgreSQL stays on the Compose network.
Run host-side database tests against a separate test database.

One migration job must exit successfully before API startup. Migrations are
baked into the image. A failed upgrade requires inspection of
`docker compose logs migrate`, correction and a new Compose run.
Keep the same Compose project name to reuse the existing volume. For an
upgrade from named containers, stop the old stack using its original file
before starting this one. Do not use volume removal.

Check the two image builds and use the Compose smoke job on an isolated
project to verify a write survives recreation. Authentication and production
TLS remain release blockers. Codex assisted Ayaz with all files in this PR.
Independent review is pending.

Для защиты. Браузер обращается к Nginx на одном порту. Страница приходит
из отдельного образа, а запросы заказов перенаправляются в FastAPI. Миграции
запускаются один раз до API. Если они упали, API не стартует. Для проверки
создаём заказ, пересоздаём контейнеры и ищем заказ по старому коду.

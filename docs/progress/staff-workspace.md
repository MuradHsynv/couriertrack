# codex/staff-workspace

Verify session state before rendering staff screens. Support login, logout, same-origin request headers and protected navigation. Public tracking loads independently.

Customers should access timelines without staff access or downloading dispatcher records.

Requires backend #36 and frontend #35 plus their prerequisites. Test with REQUIRE_AUTH=true, an operator-created bootstrap account, CT_TEST_URL, CT_DISPOSABLE_DB=yes, CT_AUTH_TEST_LOGIN and CT_AUTH_TEST_PASSWORD. Use isolated accounts only. No new packages. No customer registration required.

## Verification

Frontend Docker build, ESLint, TypeScript and Vitest passed. In Chrome on the secure integration stack, session.spec.ts verified 401 before login, 200 through both order URLs after login, 401 after logout and anonymous tracking access. Inspected 1440px and 390px layouts. The initial GET /auth/me 401 is the expected signed-out response.

Codex assisted Ayaz with all changed files, tests and documentation. Independent review pending.

![Desktop](staff-workspace/login-desktop.png)
![Mobile](staff-workspace/login-mobile.png)

## Для защиты

Сначала интерфейс проверяет сессию. Если она истекла, отображается вход. После выхода кэш очищается, сервер отзывает сессию. Клиент открывает отдельный экран, который не делает запросов к служебным данным.

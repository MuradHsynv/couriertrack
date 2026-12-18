# codex/staff-management

Provide an administrator-only list, search, role selection, unlinked courier picker and confirmation dialogs for disabling and restoring access. Passwords are submitted directly and never placed in query state.

Operators can manage dispatchers and link drivers to the proper courier profile without database edits.

Requires #36 and #38. No migration or new package. Run users.spec.ts against the disposable authenticated stack with a temporary admin. Access to an account and courier availability are distinct settings.

## Verification

TypeScript, lint, Vitest and the Docker build passed. Tested signed-in administrator creation of a dispatcher, dispatcher denial on the admin endpoint, immediate session revocation on disable and continued denial of the old cookie after re-enabling. Screenshots are from the isolated test database.

Codex assisted Ayaz with all changed files, tests and documentation. Independent review pending.

![Desktop](staff-management/users-desktop.png)
![Mobile](staff-management/users-mobile.png)

## Для защиты

Вкладка видна администратору. Он создаёт диспетчера или связывает учётную запись с курьером. При отключении пользователя сервер отзывает старые сессии. Простое включение доступа не возвращает старую сессию, нужен новый вход.

# codex/react-workspace

Base PR #30 supplies the web gateway. PR #32 supplies GET /operations/orders.
Both are required before merging this UI. Branch checks alone do not prove
that the integrated workflow works. Retarget to main after both land and
repeat the browser tests. Use PR #31 for application log privacy.

The typed React interface replaces the Compose landing page. The source
demo remains at /demo. Local setup and the disposable browser-test procedure
are in frontend/README.md. npm package specifications and resolved versions
are in frontend/package.json and package-lock.json. No database change.
No authentication is supplied here. Do not expose staff links publicly.

Codex assisted Ayaz with all frontend modules, styling, packaging, tests
and documentation in this change. npm audit reported no known issues in
the tested installation. Human verification is pending.

## Local verification

TypeScript, ESLint, three Vitest tests and the Docker production build passed.
In a separate stack with #30–33, Playwright created a courier, created and
searched for an order, assigned it, advanced it to delivered, checked five
history entries, switched themes and verified the public page requested only
the public tracking endpoint. A phone-sized browser also navigated the menu,
opened the creation form and dismissed it by keyboard. The images use
synthetic local test orders.

![Desktop](react-workspace/orders-desktop.png)
![Mobile](react-workspace/orders-mobile.png)

## Для защиты

Вместо одной HTML-страницы интерфейс разбит на компоненты React.
Orders.tsx отвечает за список, Details.tsx за действия и историю,
api.ts за запросы, а Tracking.tsx получает только публичный ответ.
Почему статус не меняется сразу в браузере? Сервер сначала проверяет
переход и версию заказа. При конфликте можно обновить данные. На защите
создайте заказ, назначьте курьера и откройте ссылку на публичную историю.

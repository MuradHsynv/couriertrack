# codex/courier-mobile

Show only the current courier's active and completed deliveries. Provide pickup, navigation, delivery notes, failure reasons, retry, confirmation and refresh on conflict.

Couriers need large controls and authorized actions without dispatcher access. Navigation opens an external maps link only on request.

Requires session UI #38 and courier API #37. No additional migration or library. /my-deliveries is credential scoped. Use the isolated secure test stack with courier.spec.ts.

## Verification

TypeScript, ESLint, Vitest and Docker build passed. Signed in as a courier in a 390px browser, confirmed pickup, failed an attempt, retried and marked delivered, then checked completed deliveries and that dispatcher access returned 403. Also checked sign-out. Screenshots show synthetic orders.

Codex assisted Ayaz with all changed files, tests and documentation. Independent review pending.

![Desktop](courier-mobile/courier-desktop.png)
![Mobile](courier-mobile/courier-mobile.png)

## Для защиты

Курьер видит свои задания и подтверждает действия с телефона. После неудачной попытки он указывает причину. Сервер решает, можно ли повторить доставку. После успешной доставки заказ переходит в список завершённых. Тест также проверяет запрет доступа к кабинету диспетчера.

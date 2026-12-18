# codex/live-dispatch

Let a signed-in courier start a shift, explicitly opt into foreground location sharing and end the shift. Update every 20 seconds while visible. Dispatchers poll every 10 seconds and can follow a point. Label stale readings after 90 seconds. No history or public GPS.

A dispatcher can see the last device update separately from pickup and delivery pins. Losing GPS does not block the ordinary delivery workflow.

Requires #39 and #41. Enable HTTPS outside localhost. The browser must remain in the foreground. Confirm consent, retention cleanup and map provider requirements before rollout. This uses short polling, with no separate GPS service or broker.

## Verification

TypeScript, ESLint, five Vitest tests and container build passed. Three secure Playwright flows passed, including no sample before consent, simulated location and removal. Two independent browser contexts verified the dispatcher marker appeared, followed the simulated courier and disappeared on shift end. Screenshots use simulated geolocation. Physical mobile sensors and background OS tracking were not tested.

Codex assisted Ayaz with all changed files, tests and documentation. Independent review pending.

![Desktop](live-dispatch/sharing-desktop.png)
![Mobile](live-dispatch/sharing-mobile.png)

## Для защиты

Курьер начинает смену и отдельно разрешает передачу GPS. Пока страница видима, браузер отправляет позицию каждые 20 секунд. Диспетчер получает обновления каждые 10 секунд. Зелёная точка показывает положение курьера, цветные метки — адреса. Завершение смены удаляет координаты.

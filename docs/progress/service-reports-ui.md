# codex/service-reports-ui

Add a responsive Reports view to the service deployment. Display current delivery state counts and the latest observed snapshots for up to 30 Baku dates.

Let staff inspect delivery progress and compare observations without querying service databases.

Requires #55 and #56. Set VITE_REPORTS only on builds backed by the reporting API. Changes are private to staff. Each date records the latest all-time snapshot viewed that day.

## Verification

Docker frontend build, lint and unit tests passed. Chrome compared the report against the delivery API and checked the layout at 1440px and 390px. All six service browser tests passed.

Codex assisted Ayaz with all changed files, tests and documentation. Independent review pending.

![Desktop](service-reports-ui/reports-desktop.png)
![Mobile](service-reports-ui/reports-mobile.png)

## Для защиты

Диспетчер видит текущие показатели и историю наблюдений. Сервис сохраняет последнюю сводку за каждый день по времени Баку.

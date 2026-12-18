# codex/order-manifest

Download up to 2,000 orders across result pages using the current filters. Personal delivery details are opt-in. Export UTC timestamps and protect spreadsheet cells that resemble formulas.

Dispatchers can hand off a delivery list without copying one page at a time or exporting private addresses by default.

Built on #48. Requires the paginated workspace from #32. Each batch uses existing staff access checks. This browser-side report is not an atomic database snapshot. A changing count or duplicate order stops the export. Use a quiet period for a consistent handoff.

## Verification

Type and lint checks, nine unit tests, production frontend build and five Chrome workflows passed. Checked real downloads for filtered rows with and without addresses, changed counts, duplicate rows, special characters and mobile layout.

Codex assisted Ayaz with all changed files, tests and documentation. Independent review pending.

![Desktop](order-manifest/export-desktop.png)
![Mobile](order-manifest/export-mobile.png)

## Для защиты

Диспетчер выбирает фильтры и выгружает совпадающие заказы со всех страниц в CSV. По умолчанию имена и адреса исключены. Их можно добавить отдельно для сотрудников, которым они нужны.

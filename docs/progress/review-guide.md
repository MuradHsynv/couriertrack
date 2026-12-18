# Reviewing the CourierTrack extension

The original semester baseline is `02a97ca`. This is a separate production
extension. Each feature has its own commit and pull request. The base column
shows the original comparison branch. A UI branch can pass its own build
while still requiring a separate backend PR for the feature to work.

| PR | Change | Base | Integration notes |
| --- | --- | --- | --- |
| [#29](https://github.com/MuradHsynv/couriertrack/pull/29) | Audit and rollout plan | main | Scope and release gates |
| [#30](https://github.com/MuradHsynv/couriertrack/pull/30) | Split frontend and API images | main | Private DB, one migration job and web gateway |
| [#31](https://github.com/MuradHsynv/couriertrack/pull/31) | Private tracking logs | main | Protect reference lookups on every API path |
| [#32](https://github.com/MuradHsynv/couriertrack/pull/32) | Order search and status counts | main | Server paging, Baku dates and filters |
| [#33](https://github.com/MuradHsynv/couriertrack/pull/33) | Pickup and destination pins | main | Migration 004, versioned coordinates |
| [#34](https://github.com/MuradHsynv/couriertrack/pull/34) | React dispatcher and public tracker | #30 | Also needs #32. Use #31 for privacy |
| [#35](https://github.com/MuradHsynv/couriertrack/pull/35) | Interactive dispatch map | #34 | Also needs #33. Set the map provider before public use |
| [#36](https://github.com/MuradHsynv/couriertrack/pull/36) | Staff accounts and sessions | #33 | Migration 005. Combine with #30 and #31 |
| [#37](https://github.com/MuradHsynv/couriertrack/pull/37) | Courier permissions | #36 | Only the assigned courier can update a job |
| [#38](https://github.com/MuradHsynv/couriertrack/pull/38) | Staff login and logout | #35 | Also needs #36. Public tracking stays anonymous |
| [#39](https://github.com/MuradHsynv/couriertrack/pull/39) | Mobile courier queue | #38 | Also needs #37. Test retry and completion |
| [#40](https://github.com/MuradHsynv/couriertrack/pull/40) | Staff management | #38 | Administrators can create and deactivate accounts |
| [#41](https://github.com/MuradHsynv/couriertrack/pull/41) | Current courier location API | #37 | Migration 006. Session-scoped latest sample |
| [#42](https://github.com/MuradHsynv/couriertrack/pull/42) | Foreground position sharing | #39 | Also needs #41. Explicit opt-in and dispatcher polling |
| [#43](https://github.com/MuradHsynv/couriertrack/pull/43) | Notification outbox and receipts | #41 | Migration 007. Record delivery jobs in the order transaction |
| [#44](https://github.com/MuradHsynv/couriertrack/pull/44) | Separate local email worker | #43 | Use #30 networking. Local SMTP sink only |
| [#45](https://github.com/MuradHsynv/couriertrack/pull/45) | Dispatcher inbox | #42 | Also needs #43. Optional #44 for email job processing |
| [#46](https://github.com/MuradHsynv/couriertrack/pull/46) | PostgreSQL restore rehearsal | #30 | Compare counts and latest statuses on a quiet copy |
| [#47](https://github.com/MuradHsynv/couriertrack/pull/47) | Gateway access rules | #45 | Use #31 for API log privacy. Block private worker routes |
| [#48](https://github.com/MuradHsynv/couriertrack/pull/48) | Private HTTPS staging | #47 | Also needs the staff and order APIs. Use a new volume |
| [#49](https://github.com/MuradHsynv/couriertrack/pull/49) | Filtered CSV manifests | #48 | Uses #32. Private fields require explicit selection |
| [#50](https://github.com/MuradHsynv/couriertrack/pull/50) | Scheduled location cleanup | #48 | Also needs #41. Monitor successful sweeps |

## Integration order

1. Review the five main-based PRs #29–33. Preserve the existing data volume
   and keep any public endpoint behind access controls during integration.
2. Apply the backend from #36, #37, #41 and #43 in that order. Keep all
   staff router dependencies, the source demo file check and the privacy
   headers and route-template logging. Check that Alembic has one head, 007.
3. Combine #34, #35, #38 and #39 with the corresponding APIs. Include #40
   for administrators. Add #42 and #45, keeping the inbox available only to
   dispatchers and admins and account management only to admins.
4. Include #44 for a local inbox simulation. Keep the worker scan and
   Compose tests when combining CI changes from #30, #36, #44, #46 and #47.
   Test #48 and #50 together on isolated secrets and data. Include #49 for
   the export workflow. The local mail overlay must remain off in staging.
5. Before merging each child, compare its diff with the updated target.
   Squash merges can leave the original parent commits in a child branch.
   Reapply only the feature commit on the updated base when necessary.
   Recheck CI on the resulting head and obtain independent review. A green
   result for an earlier target cannot verify this new combination.

Use `gh pr view NUMBER --json author,baseRefName,headRefOid,commits,reviewDecision`
and `gh pr checks NUMBER` to check the actual review state.

## Combined test record

The 18 December 2026 rehearsal used disposable PostgreSQL 16 data, simulated
GPS and local mail. The combined application passed 328 Python tests with
98.15% statement coverage of the application package, nine frontend unit
tests and ten Chrome scenarios. The test client emitted an HTTPX deprecation
warning. The web package audit reported no known vulnerabilities at test time.
Use the per-feature records to inspect the scope and screenshots.

| Check | Observed result |
| --- | --- |
| Dispatch and customer tracking | Creation through delivery, five history entries, mobile navigation and privacy passed |
| Maps and courier | Tile outage, stale edits, opt-in GPS, end shift and failed-attempt retry passed |
| Accounts | Protected URLs denied anonymous access. Logout and administrator revocation invalidated sessions |
| Notifications | A sample order saved during the mail outage. The queued message reached the local sink after restart |
| CSV | The default excluded addresses. Opting in included the selected delivery details |
| Recovery | Latest drill restored 27 orders, 12 couriers and 81 events at revision 007 |
| HTTPS | Certificate verification, 12 routes, cookie flags and restricted database role passed |
| Retention | An expired sample was cleared, a fresh sample was retained and an expired session lost its shift |

## Reproduce the checks

Use the combined checkout. Create separate disposable Compose projects for
development and signed-in tests. Use different loopback ports and new data
volumes. Never point these commands at an operational database.

- Run the backend test suite against PostgreSQL and use the coverage gate in
  the CI workflow. Run the web type check, lint, unit tests and build.
- For the demo set `CT_TEST_URL` to its local address, set
  `CT_DISPOSABLE_DB=yes` and run
  `npm --prefix frontend run e2e -- workspace.spec.ts map.spec.ts manifest.spec.ts tracking-limit.spec.ts`.
- For the private project set `REQUIRE_AUTH=true` in its isolated environment
  before starting it and bootstrap a test administrator. Set `CT_TEST_URL`
  to the private project and provide `CT_AUTH_TEST_LOGIN` and
  `CT_AUTH_TEST_PASSWORD` in the test process only. Run
  `npm --prefix frontend run e2e -- session.spec.ts courier.spec.ts locations.spec.ts users.spec.ts inbox.spec.ts`.
- For mounted secrets, TLS, restore drills, foreground GPS and the mail sink,
  follow the corresponding progress notes in their feature PRs.

## Release decision

No public release has been verified. Before public traffic, require approved
changes and a new integrated build, production secrets and certificates, an
approved map provider, load and rollback evidence, encrypted retained backups
and monitoring. Review location retention, staff access, customer privacy
and any external delivery provider. The local sink provides no real email.
Road routing, automatic geocoding, proof of delivery attachments, customer
accounts, payments and advanced analytics remain outside this implementation.

Codex assisted Ayaz with this guide. Independent review is pending.

## Для защиты

Изменения разбиты на отдельные PR. Сначала проверяем сервер и права доступа,
затем экраны, которые вызывают эти методы. Например, карта из #35 сохраняет
точки через #33, а положение курьера из #42 поступает через #41. Поэтому
сборка одного интерфейса ещё не доказывает, что весь сценарий работает.

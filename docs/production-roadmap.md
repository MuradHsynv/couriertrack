# CourierTrack production extension

Baseline: main at 02a97ca (PR #28). On 18 December 2026 all 297 existing tests
passed on an isolated PostgreSQL 16 instance with 98.74% statement coverage.
GitHub showed no outstanding PRs at the start of the audit. This is a starting
point for development, not evidence of a production deployment.

## Scope and constraints

The semester playbook explicitly excludes heavy SPAs, maps, GPS, full authentication,
payments, real messaging, queues, microservices and Redis. Keep the original
FastAPI demo, its public response contract and hard-part checks reproducible.
Treat this roadmap as a proposed extension. Keep changes reviewable and preserve
the original scope at the baseline revision for the academic demonstration.

## Audit, delivery order and release checks

| Priority | Work and evidence at baseline | Depends on | Acceptance test |
| --- | --- | --- | --- |
| P0 security | Staff APIs accept anonymous requests. A caller can set X-Actor. | Identity schema and bootstrap | Login, revoke and expire sessions. Reject spoofing, cross-courier access, CSRF and anonymous staff writes on every route alias. |
| P0 privacy | Middleware logs raw paths containing tracking references. The public lookup echoes unknown input. | None | Exercise unknown and valid references, inspect application, server and proxy logs and public fields. |
| P0 operations | One image bundles UI and API. Every replica migrates on startup. Host ports include PostgreSQL. | None | Start a clean stack twice, serve UI and API on one origin, preserve data, scan both images and test failed migration startup. |
| P1 architecture | The status engine, versioned order write, courier lock and history require one transaction. | Existing boundary tests | Keep one transactional core. Version HTTP routes without breaking old clients. Race and rollback suites stay green. |
| P1 interface | A single HTML file handles all roles. Orders display only the first page. | Web gateway | Migrate to a typed frontend with responsive navigation, themes, accessible feedback, search, pagination, order history and role-specific actions. Test desktop and phone. |
| P1 dispatch | No coordinates, dispatch map or geocoding | Private staff API, nullable verified points | Place and correct stops, list unlocated orders, filter the map, assign an eligible courier and handle stale writes. Never put coordinates in public tracking. |
| P1 delivery | No shifts, courier view, delivery evidence or location sharing | Identity, assignment, map | Exercise pickup through delivery on a phone, denial of GPS consent, stale positions, shift end, private uploads and retry after disconnect. |
| P1 customer | Basic public timeline only | Public API, privacy checks | Test shareable links, failure and cancellation states, lookup limits, clear language and redacted responses. |
| P2 operations | No delivery windows, priorities, detailed parcel data or bulk processing | Orders and identity | Test server filters, validation, per-row import results, exports, labels and authorized edits. |
| P2 analytics | No dashboard or operational reports | Scoped queries and timestamps | Reconcile each metric with fixtures including empty periods, failed attempts, Baku day boundaries and cancelled orders. Verify drill-downs and exports. |
| P2 services | No reliable notification delivery | Identity, consent, event outbox | Stop and restart a worker, deduplicate retries, handle a provider outage and inspect local email without rolling back orders. |
| P2 routing | No route planner, proximity suggestions or zones | Geocoding and location policy | Compare routing and fallback estimates, honor capacity, priority, time windows, manual override and provider limits. Evaluate PostGIS with measured queries. |
| P2 business | No customers, returns, pricing or COD reconciliation | Authorized workflows and approved money/lifecycle rules | Test repeat orders, exception resolution, normalized currency rounding, reconciliation, invoices and audit trails. Live payments stay off. |
| Release | No tested backup, reverse proxy TLS, deployment rollback, load evidence or service monitoring | All production-critical flows | Restore a backup into a separate database, upgrade and roll back in staging, test HTTPS, alerting, live/readiness checks, saturation, provider outages and end-to-end journeys. |

## Working agreement

Use one branch, one logical commit and one PR per feature. Target main whenever
possible. Record dependencies on stacked PRs and check CI again on retarget.
For repeatable status, read the live PR list with `gh pr list --state all --limit 100`
and inspect each head with `gh pr checks NUMBER`. Treat implementation, local
verification, CI, independent review, merge and deployment as separate milestones.
Each extension contributes a short record in `docs/progress/` with its branch,
scope, test evidence, dependencies and remaining risks. Do not infer approval
from test results.

## Service boundaries

Keep the status engine as the only state writer. Persist domain events in an
outbox in the same transaction if an external consumer is introduced. Extract
notifications first when an independent retry policy is needed. Split location
ingestion only after measuring write load and retention requirements. Require
versioned contracts, authentication, idempotent processing, observable failures
and owned storage before calling an extracted component a service. Do not add
a broker or cache without measuring the cost and benefit.

## Release decision

No public rollout is approved by this plan. Block exposure until authentication,
privacy, migration safety, private networking, secrets, HTTPS, recovery, load
testing and operational monitoring have evidence in an isolated environment.

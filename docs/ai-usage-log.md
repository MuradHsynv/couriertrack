
# AI Usage Log

This log records actual AI assistance, the files involved, and human verification. Drafted files must not be reported as tested or approved before verification.

| Date | Team member | AI Tool | Task / Purpose | Files | Verification | PR |
|---|---|---|---|---|---|---|
| 2026-12-09 | Nermin (R5) | ChatGPT | Drafted governance documentation based on the CourierTrack playbook. | `.github/pull_request_template.md`, `docs/dependencies.md`, `docs/ai-usage-log.md` | File locations checked. Ayaz reviewed and approved PR #2. Further verification remains pending. | [PR #2](https://github.com/MuradHsynv/couriertrack/pull/2) |
| 2026-12-09 | Nermin (R5) | ChatGPT | Drafted 10 user stories and acceptance criteria based on the CourierTrack playbook. | `docs/user-stories.md` | Reviewed and approved by Murad. CI checks passed. Merged into main. | [PR #6](https://github.com/MuradHsynv/couriertrack/pull/6) |
| 2026-12-10 | Nermin (R5) | ChatGPT | Drafted 16 Given-When-Then acceptance scenarios covering BR-1 to BR-10. | `docs/gwt-scenarios.md` | Reviewed and approved by Murad. All four CI checks passed. | [PR #10](https://github.com/MuradHsynv/couriertrack/pull/10) |
| 2026-12-09 | Nermin (R5) | ChatGPT | Drafted three architecture decision records covering architecture, technology, and concurrency. | `docs/adr/ADR-001-architecture.md`, `docs/adr/ADR-002-technology.md`, `docs/adr/ADR-003-concurrency.md` | Reviewed and approved by Murad. All four CI checks passed. Merged into main. | [PR #11](https://github.com/MuradHsynv/couriertrack/pull/11) |
| 2026-12-11 | Nermin (R5) | ChatGPT | Drafted C4 system context and container diagrams based on the CourierTrack playbook. | `docs/c4/context.md`, `docs/c4/container.md` | Drafts committed to `docs/c4-diagrams`. Verification against the actual implementation and architecture review are pending. |[PR #17](https://github.com/MuradHsynv/couriertrack/pull/17)|
| 2026-12-12 | Nermin (R5) | ChatGPT | Expanded the project README with setup instructions, Docker Compose configuration, database migrations, development commands, architecture, and public tracking documentation. | `README.md` | Reviewed and approved by Murad. All four CI checks passed. Squash-merged into main. | [PR #18](https://github.com/MuradHsynv/couriertrack/pull/18) |
| 2026-12-12 | Nermin (R5) | ChatGPT | Reviewed existing courier and order schema validation tests to identify coverage gaps and avoid duplicate tests. | `tests/unit/test_couriers_schemas.py`, `tests/unit/test_orders_schemas.py` | Reviewed existing tests and schema definitions. No new tests were created or executed. | Not submitted |
| 2026-12-09 | Qedir (R2) | Claude Code | Generated Alembic setup, migrations 001 (couriers) and 002 (orders), and schema tests for step R2-S1 from the playbook's section 6.2 contract. | `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako`, `migrations/versions/001_create_couriers.py`, `migrations/versions/002_create_orders.py`, `tests/integration/test_migrations.py` | Run locally against PostgreSQL 16: single Alembic head, upgrade/downgrade cycle, 24 tests passed (91.8% coverage), ruff check and format clean. Approved by Murad (R1) in PR #7 with all CI checks green. Line-by-line review by Qedir pending. | [PR #7](https://github.com/MuradHsynv/couriertrack/pull/7) |
| 2026-12-09 | Qedir (R2) | Claude Code | Generated the couriers model, request/response schemas, and repository with the `SELECT ... FOR UPDATE` row lock, plus their tests, for step R2-S2 from Prompt 2B. | `src/couriertrack/couriers/models.py`, `src/couriertrack/couriers/schemas.py`, `src/couriertrack/couriers/repository.py`, `tests/unit/test_couriers_schemas.py`, `tests/integration/test_couriers_repository.py` | Run locally against PostgreSQL 16: 44 tests passed (93.6% coverage, couriers module 100%), row-lock test passed 5/5 runs, ruff check and format clean. Approved by Murad (R1) in PR #8 with all CI checks green. Line-by-line review by Qedir pending. | [PR #8](https://github.com/MuradHsynv/couriertrack/pull/8) |
| 2026-12-09 | Qedir (R2) | Claude Code | Generated the courier service (create, list, deactivation guard with row lock), the `/couriers` endpoints and their router wiring, shared integration-test fixtures, and tests for step R2-S3 from Prompt 2B. | `src/couriertrack/couriers/service.py`, `src/couriertrack/couriers/api.py`, `src/couriertrack/main.py`, `tests/integration/conftest.py`, `tests/integration/test_couriers_service.py`, `tests/integration/test_couriers_api.py`, `tests/integration/test_couriers_repository.py`, `tests/integration/test_migrations.py` | Run locally against PostgreSQL 16: 59 tests passed (94.6% coverage, couriers module 100%), ruff check and format clean. Real app checked: POST 201 and GET 200; PATCH returns 500 until `orders/repository.py` (R2-S4) provides the real ActiveOrderCounter. Line-by-line review by Qedir pending. | [PR #9](https://github.com/MuradHsynv/couriertrack/pull/9) |
| 2026-12-10 | Qedir (R2) | Claude Code | Generated the orders model, request/response schemas, and repository (OrdersPort with the `update_if_version` optimistic lock, ActiveOrderCounter), plus their tests and shared test fixtures, for step R2-S4 from Prompt 2C. | `src/couriertrack/orders/models.py`, `src/couriertrack/orders/schemas.py`, `src/couriertrack/orders/repository.py`, `tests/unit/test_orders_schemas.py`, `tests/integration/test_orders_repository.py`, `tests/integration/test_couriers_api.py`, `tests/integration/conftest.py` | Run locally against PostgreSQL 16: 96 tests passed (89.9% coverage, orders module 100%), two-writer version test passed 5/5 runs, ruff check and format clean. Real app checked: `PATCH /couriers/{id}` now returns 409/200 with the real counter (was 500). Line-by-line review by Qedir pending. | [PR #15](https://github.com/MuradHsynv/couriertrack/pull/15) |
| 2026-12-12 | Qedir (R2) | Claude Code | Generated the order service (CT- reference generation with collision retry, initial history event, single commit), the `/orders` endpoints and their router wiring, repository `add`/`list_orders`, and tests for step R2-S5 from Prompt 2C. | `src/couriertrack/orders/service.py`, `src/couriertrack/orders/api.py`, `src/couriertrack/orders/repository.py`, `src/couriertrack/orders/schemas.py`, `src/couriertrack/main.py`, `tests/unit/test_reference_codes.py`, `tests/integration/test_orders_service.py`, `tests/integration/test_orders_api.py` | Run locally against PostgreSQL 16: 194 tests passed (97.2% coverage), ruff check and format clean, module-boundary tests pass. Real app checked: POST /orders 201 with one CREATED history event carrying X-Actor; GET endpoints 200; bad status filter 422. Line-by-line review by Qedir pending. | [PR #21](https://github.com/MuradHsynv/couriertrack/pull/21) |
| 2026-12-12 | Qedir (R2) | Claude Code | Generated mock-based unit tests (create_autospec doubles, no database) for reference format, reference-collision retry, active-order counting including FAILED, and the courier deactivation guard, for step R2-S6 from Prompt 2C. | `tests/unit/test_orders_couriers.py` | Run locally: 11 tests pass in under half a second; full suite 285 passed, none skipped (98.0% coverage); ruff clean. Mutation check: five injected bugs (retry limit, missing commit, weakened guard, missing rollback, FAILED dropped from active statuses) were each caught, then reverted. Line-by-line review by Qedir pending. | [PR #25](https://github.com/MuradHsynv/couriertrack/pull/25) |

## Verification Checklist

- [ ] Review all AI-assisted files and confirm understanding.
- [ ] Verify documentation against the team's actual implementation.
- [ ] Run schema validation tests against the implemented Pydantic schemas.
- [ ] Verify any additional dependencies on PyPI.
- [ ] Confirm no credentials or private customer information were shared with AI tools.

## Notes

- AI-generated drafts require human review before merging.
- PR #2 contains only the three governance files.
- Remaining drafts will be submitted in separate pull requests.
- AI usage records will be updated as verification and testing are completed.

## Production extension

On 2026-12-18 Codex assisted Ayaz with the repository audit and
[production roadmap](production-roadmap.md). Automated baseline verification
used isolated PostgreSQL. Human review is pending. Subsequent feature records
are maintained separately under `docs/progress/` to avoid concurrent edits
to this shared log.

# AI Usage Log

Record actual AI assistance, the precise files involved, and what the author personally verified. Do not record unperformed tests or human reviews as complete.

| Date | Team member | Tool | Task / prompt summary | Exact files or functions assisted | Human verification and changes | PR |
|---|---|---|---|---|---|---|
| 2026-12-09 | Nermin (R5) | ChatGPT | Draft Nermin-owned project documentation and schema-test starter files from the CourierTrack playbook (Section 11). | `.github/pull_request_template.md`, `docs/dependencies.md`, `docs/ai-usage-log.md`, `docs/user-stories.md`, `docs/gwt-scenarios.md`, `docs/adr/ADR-001-architecture.md`, `docs/adr/ADR-002-technology.md`, `docs/adr/ADR-003-concurrency.md`, `docs/c4/context.md`, `docs/c4/container.md`, `tests/unit/test_validation_schemas.py`, `README.md` | AI-generated drafts; Nermin's review, reconciliation with actual team code, and runtime tests are **pending**. This entry itself was updated with AI assistance. | Not opened yet |

## Verification checklist
- [ ] Nermin personally reviewed and can explain all AI-assisted files.
- [ ] Any newly proposed packages were verified on PyPI and recorded in `docs/dependencies.md`.
- [ ] Schema tests were run against the team's actual code; documentation checked against implemented behavior.
- [ ] Confirm that no credentials or private customer data were supplied to AI tools.

Keep this log updated after each real verification or PR; do not tick boxes prematurely.

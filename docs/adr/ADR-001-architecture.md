# ADR-001: Adopt a Modular Monolith Architecture

- **Status:** Proposed — pending team review
- **Date:** 2026-12-09
- **Decision owners:** CourierTrack team (R5 documents the decision)

## Context

CourierTrack must manage courier assignments, order states, and append-only status history reliably within a short student-project sprint. In particular, BR-7 requires a successful status change and its history event to be saved atomically. The team also needs to divide work among five members without allowing modules to modify each other's implementation details.

The proposed modules are `orders`, `couriers`, `tracking`, `web`, and `shared`. The status engine is the single allowed writer of existing order status changes.

## Options considered

1. **Modular monolith:** One FastAPI application with explicit domain boundaries and a shared PostgreSQL database. Modules interact through ports and dependency injection.
2. **Microservices:** Independently deployed services for orders, couriers, and tracking. This introduces network calls and distributed-transaction complexity for cross-domain operations.
3. **Unlayered monolith:** One application without enforced domain boundaries. This is initially simpler but makes direct cross-module calls, accidental status writes, and testing harder to control.

## Decision

Use a **modular monolith** with domain modules `orders`, `couriers`, and `tracking`, a lightweight `web` module, and shared infrastructure in `shared`.

- Define cross-module contracts using Python `typing.Protocol`: `OrdersPort`, `CouriersPort`, `ActiveOrderCounter`, `HistoryPort`, and `StatusEnginePort`.
- Wire concrete repositories and services at the composition root, `src/couriertrack/shared/dependencies.py`.
- Do not import implementation files (`models.py`, `repository.py`, `service.py`, `api.py`) across domain boundaries. Cross-module domain imports are restricted to `*.ports` or `shared`.
- Route status changes through `src/couriertrack/tracking/engine.py`. It is the sole caller of `OrdersPort.update_if_version()` for order state changes.
- Use one SQLAlchemy session per request so related order and history writes can be committed as a single transaction.
- Verify boundaries and the single-writer rule with architecture tests.

## Consequences

**Benefits**
- Atomic state/history writes support BR-7 without a distributed transaction protocol.
- Clear module ownership lets team members develop in parallel.
- A single FastAPI/Docker Compose deployment simplifies demonstration and local setup.
- Explicit ports and architecture tests reduce accidental coupling.

**Trade-offs**
- Modules are deployed together and share a database; they cannot scale or release independently.
- The team must maintain dependency wiring and architecture tests to preserve boundaries.
- Changes to shared contracts require coordination across module owners.

## Verification before acceptance

- [ ] Murad verifies that architecture checks enforce the import and single-writer rules.
- [ ] Royal confirms status changes go through the tracking engine.
- [ ] Team confirms shared database transaction boundaries match the implementation.

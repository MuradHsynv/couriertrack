# ADR-002: Select the CourierTrack Technology Stack

- **Status:** Proposed — pending team review
- **Date:** 2026-12-09
- **Decision owners:** CourierTrack team (R5 documents the decision)

## Context

CourierTrack needs a small HTTP API, validated input schemas, persistent order and courier data, transactional state history, and a simple dispatcher/customer interface. The project's concurrency requirements include row-level locking and reliable tests of simultaneous assignments. The implementation must be simple enough for a five-person team to build, run, and explain during the defense.

## Options considered

1. **Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL 16 + plain HTML/CSS/JavaScript:** Typed API, migrations, proper PostgreSQL row locks, and a zero-build browser UI served by FastAPI.
2. **Python API + SQLite:** Easy local setup, but SQLite does not implement PostgreSQL-style `SELECT ... FOR UPDATE` row locks and is unsuitable for the specified concurrency checks.
3. **Node.js or Java backend with a separate frontend toolchain:** Viable alternatives but would add a different application stack and, for a separately built frontend, more setup and integration work within this sprint.

## Decision

Use:

| Layer | Selected technology | Reason |
|---|---|---|
| Language | Python 3.12 | Consistent implementation and testing environment |
| HTTP API | FastAPI | Pydantic-based request validation and automatic HTTP 422 responses for invalid request bodies |
| Data access | SQLAlchemy 2 | Explicit ORM/database operations and SQLAlchemy sessions |
| Schema migrations | Alembic | Ordered PostgreSQL migration chain (001 → 002 → 003) |
| Database | PostgreSQL 16 | Transactions, `SELECT ... FOR UPDATE` row locks, and realistic concurrency tests |
| UI | Plain HTML/CSS/JavaScript | One lightweight page served by FastAPI; no Node/npm build step |
| Packaging/runtime | Docker Compose | Application and PostgreSQL run together for local demonstration |

## Consequences

**Benefits**
- PostgreSQL permits the courier row-locking approach needed by BR-5 and BR-6.
- Pydantic/FastAPI validation gives a standard 422 response path for malformed input.
- The team can exercise API, database, and UI through a compact local deployment.
- Alembic records database changes rather than relying on manual table creation.

**Trade-offs**
- PostgreSQL and Docker Compose add some local setup compared with a standalone SQLite file.
- The single-file web UI avoids build complexity but provides fewer frontend abstractions than a modern framework.
- API error-envelope consistency still needs explicit FastAPI exception handlers; default validation alone does not guarantee the project's custom error JSON shape.

## Verification before acceptance

- [ ] Qedir confirms PostgreSQL, SQLAlchemy models, and Alembic migrations are implemented.
- [ ] Murad confirms Docker Compose and CI use PostgreSQL for concurrency-sensitive tests.
- [ ] Ayaz confirms `GET /` serves the intended zero-build web interface.
- [ ] Team checks API validation responses against the agreed `VALIDATION_ERROR` envelope.

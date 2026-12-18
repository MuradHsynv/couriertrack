# CourierTrack - C4 Container and Module Diagram

## Purpose

This view shows the intended runtime containers and internal modular-monolith boundaries. The FastAPI application contains separate domain modules; these are **modules in one application**, not independent microservices or independently deployed containers.

## Containers and Internal Modules (C4 Level 2 with Module Detail)

```mermaid
flowchart TB
    dispatcher["Dispatcher"]
    customer["Public Customer"]
    courier["Courier (delivery operations)"]

    subgraph compose["Docker Compose Deployment"]
        direction TB
        subgraph app["FastAPI Application Container - Python 3.12"]
            direction TB
            orders["orders/<br/>Order creation, listing and details"]
            couriers["couriers/<br/>Courier registration and availability"]
            tracking["tracking/<br/>Status engine, immutable history and public tracking"]
            shared["shared/<br/>Configuration, SQLAlchemy session, dependency wiring, errors and logging"]
        end
        web["Nginx frontend<br/>Static UI and same-origin proxy"]
        migrate["One-off Alembic job<br/>API image"]
        db[("PostgreSQL 16<br/>couriers, orders, status_history")]
        migrate -->|Upgrade before API starts| db
    end

    dispatcher -->|Browser UI / REST operations| web
    customer -->|Reference lookup| web
    courier -.->|Delivery updates communicated to| dispatcher
    web -->|HTTP requests| orders
    web -->|HTTP requests| couriers
    web -->|HTTP requests| tracking

    orders -.->|HistoryPort protocol| tracking
    tracking -.->|OrdersPort| orders
    tracking -.->|CouriersPort protocol| couriers
    couriers -.->|ActiveOrderCounter protocol| orders

    shared -.->|Configuration, request session, DI wiring| orders
    shared -.->|Configuration, request session, DI wiring| couriers
    shared -.->|Configuration, request session, DI wiring| tracking

    orders -->|SQLAlchemy 2| db
    couriers -->|SQLAlchemy 2| db
    tracking -->|SQLAlchemy 2| db
```
### ActiveOrderCounter dependency

The `ActiveOrderCounter` interface is declared in the Couriers module and implemented by the Orders repository. It is injected into the Couriers service to check active orders before courier deactivation.
## Architecture Rules

1. **One transactional API:** Orders, couriers, tracking and shared infrastructure run together in FastAPI. Nginx serves the frontend separately and proxies browser requests.
2. **Ports-only cross-module imports:** Domain modules communicate through interfaces declared in `*.ports.py` (for example `OrdersPort`, `CouriersPort`, `ActiveOrderCounter`, `HistoryPort` and `StatusEnginePort`), not another module's internal model/repository/service files.
3. **Composition root:** `shared/dependencies.py` wires the concrete implementations to these interfaces.
4. **Single status writer:** `tracking/engine.py` alone calls `OrdersPort.update_if_version()` to change order status; successful status changes and history inserts happen atomically.
5. **Data storage:** PostgreSQL 16 stores the `couriers`, `orders` and append-only `status_history` tables. SQLAlchemy 2 supplies persistence; Alembic manages migrations.
6. **Concurrency:** The expected design uses optimistic order version checks and PostgreSQL `SELECT ... FOR UPDATE` courier row locks under `READ COMMITTED` isolation.
7. **Public privacy:** `GET /track/{reference}` returns only the tracking reference, status and privacy-safe history events. It does not return internal personal data or free-text notes.

## Deployment and Scope Notes

- Compose runs the frontend, API and database, with a migration job before API startup.
- Running FastAPI from a source checkout preserves the original lightweight UI at `GET /`.

## Reference

CourierTrack Complete Team Playbook: Sections 1, 4, 6, 10 and 11 (Step 5, C4 diagrams).

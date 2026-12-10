# ADR-003: Combine Optimistic Order Versioning with Pessimistic Courier Locks

- **Status:** Proposed — pending team review
- **Date:** 2026-12-09
- **Decision owners:** CourierTrack team (R5 documents the decision)

## Context

Two dispatchers may update one order at the same time, or try to assign orders to a courier when only one capacity slot remains. CourierTrack must prevent lost order updates (BR-9), keep courier active-order counts within `MAX_ACTIVE_ORDERS = 5` (BR-5), protect deactivation decisions (BR-6), and write successful status changes and history events atomically (BR-7).

The active statuses are `ASSIGNED`, `PICKED_UP`, `IN_TRANSIT`, and `FAILED`; a failed delivery continues to occupy courier capacity. PostgreSQL runs at `READ COMMITTED` isolation for this workflow.

## Options considered

1. **No explicit concurrency controls:** Simpler, but allows stale updates and competing assignments to violate invariants.
2. **Only optimistic version checks:** Protects updates to the same order, but does not serialize capacity checks across different orders assigned to one courier.
3. **Only pessimistic locks:** Could serialize all relevant operations but increases lock scope and contention.
4. **Combined approach:** Version-check order writes and row-lock the courier while validating its capacity or deactivation. This protects both independent invariants.

## Decision

Adopt **combined optimistic and pessimistic locking**.

### Order version conflicts (BR-9)

- Each order has integer `orders.version` (initially `0`).
- The tracking engine checks any supplied `expected_version` and performs an atomic conditional write through `OrdersPort.update_if_version()`:

```sql
UPDATE orders
SET status = :new_status,
    version = version + 1,
    updated_at = now()
WHERE id = :id AND version = :expected_version;
```

- The real repository must apply *all* required status-dependent field changes in that same conditional update (for example `courier_id` or `delivery_attempts`).
- If the update affects zero rows, the engine rejects it with HTTP 409 `VERSION_CONFLICT`.

### Courier capacity and deactivation (BR-5, BR-6)

- Before a new assignment, `CouriersPort.get_for_update()` locks the target courier row with PostgreSQL `SELECT ... FOR UPDATE`.
- While holding that lock, the workflow verifies that the courier is active and counts active orders via `ActiveOrderCounter.count_active_orders()`.
- Assignment is rejected with HTTP 409 `COURIER_AT_CAPACITY` when the count is already at the configured limit. Assignment to an inactive courier is rejected with HTTP 409 `COURIER_INACTIVE`.
- Courier deactivation uses the same row-locking approach and rejects couriers with any active orders via `COURIER_HAS_ACTIVE_ORDERS`.
- Operations that compete for the same courier lock are serialized while the first transaction finishes.

### Transaction boundary and isolation

- FastAPI supplies one shared SQLAlchemy `Session` per HTTP request.
- Repositories call `session.flush()` as needed, **not** `session.commit()`.
- A top-level use-case (`tracking.engine.StatusEngine.change_status()` or the relevant service) commits only after all changes and required history writes succeed.
- On a domain rejection after transaction work begins, the engine/service explicitly calls `session.rollback()` to release locks and discard partial changes. Session cleanup also handles unhandled exceptions.
- All tests of locking semantics use **PostgreSQL READ COMMITTED**, not SQLite.

## Consequences

**Benefits**
- Conditional versioned writes prevent one competing status update from silently overwriting another.
- Courier row locks make the capacity check and assignment decision safe against concurrent assignments to the same courier.
- Single-transaction status/history writes protect the audit trail.

**Trade-offs and risks**
- A courier lock can cause the second transaction to wait until the first finishes.
- Every code path changing courier capacity or deactivating couriers must follow the locking convention; otherwise safety can be undermined.
- Transaction boundaries and lock ordering need integration and concurrency tests against real PostgreSQL.

## Verification before acceptance

- [ ] Qedir verifies `get_for_update()` and `update_if_version()` match the contracts.
- [ ] Royal verifies the engine is the sole status writer and history is committed atomically.
- [ ] Murad runs concurrent order-update and courier-capacity race tests on PostgreSQL.
- [ ] Team verifies expected 409 error codes and no extra history rows on rejected updates.

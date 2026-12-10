
# CourierTrack - Given-When-Then Acceptance Scenarios

## Overview

This document defines 16 Given-When-Then (GWT) acceptance scenarios for CourierTrack.

The scenarios are based on the business rules (BR-1 to BR-10) in the CourierTrack project playbook and describe the expected behavior of the order lifecycle, courier capacity controls, history tracking, validation, and public tracking API.

## GS-01 - Legal Status Transition Succeeds

**Related Rule:** BR-1

**Given** an order is in `ASSIGNED` status  
**When** the dispatcher changes its status to `PICKED_UP`  
**Then** the system returns HTTP 200  
**And** the order status becomes `PICKED_UP`  
**And** exactly one new status history event is recorded.

## GS-02 - Skipping a Status Is Rejected

**Related Rule:** BR-1

**Given** an order is in `CREATED` status  
**When** the dispatcher attempts to change its status directly to `DELIVERED`  
**Then** the system returns HTTP 409 with `INVALID_TRANSITION`  
**And** the order remains in `CREATED` status  
**And** no new history event is recorded.

## GS-03 - Delivered Orders Cannot Return to Transit

**Related Rules:** BR-2, BR-3

**Given** an order has reached `DELIVERED` status  
**When** the dispatcher attempts to change its status to `IN_TRANSIT`  
**Then** the system returns HTTP 409 with `INVALID_TRANSITION`  
**And** the order remains `DELIVERED`  
**And** no history event is added.

## GS-04 - Cancelled Orders Are Terminal

**Related Rule:** BR-2

**Given** an order is in `CANCELLED` status  
**When** a dispatcher attempts another status transition  
**Then** the system returns HTTP 409 with `INVALID_TRANSITION`  
**And** the order remains `CANCELLED`  
**And** its history remains unchanged.

## GS-05 - Cancellation After Pickup Is Rejected

**Related Rule:** BR-4

**Given** an order is in `PICKED_UP` status  
**When** the dispatcher attempts to cancel it  
**Then** the system returns HTTP 409 with `INVALID_TRANSITION`  
**And** the order remains `PICKED_UP`  
**And** no new history event is created.

## GS-06 - Cancellation Frees Courier Capacity

**Related Rules:** BR-4, BR-10

**Given** an order is in `ASSIGNED` status and belongs to an active courier  
**When** the dispatcher changes the order status to `CANCELLED`  
**Then** the system returns HTTP 200  
**And** the order's `courier_id` becomes null  
**And** the courier's active order count decreases by one  
**And** the cancellation is recorded in history.

## GS-07 - Courier Capacity Cannot Exceed Five Orders

**Related Rule:** BR-5

**Given** an active courier already has five active orders, including any `FAILED` orders  
**When** the dispatcher attempts to assign another order to that courier  
**Then** the system returns HTTP 409 with `COURIER_AT_CAPACITY`  
**And** the additional order is not assigned  
**And** the courier's active order count remains five.

**Concurrency condition:** If two dispatchers simultaneously attempt to fill the final available slot, only one assignment succeeds and the other receives HTTP 409.

## GS-08 - Inactive Couriers Cannot Receive Assignments

**Related Rule:** BR-5

**Given** a courier has `is_active = false`  
**And** an order is in `CREATED` status  
**When** the dispatcher attempts to assign the order to that courier  
**Then** the system returns HTTP 409 with `COURIER_INACTIVE`  
**And** the order remains unassigned.

## GS-09 - Courier With Active Orders Cannot Be Deactivated

**Related Rule:** BR-6

**Given** an active courier has at least one order in `ASSIGNED`, `PICKED_UP`, `IN_TRANSIT`, or `FAILED` status  
**When** the dispatcher attempts to deactivate the courier  
**Then** the system returns HTTP 409 with `COURIER_HAS_ACTIVE_ORDERS`  
**And** the courier remains active.

## GS-10 - Status History Is Complete and Immutable

**Related Rule:** BR-7

**Given** an order has been created and has undergone valid status transitions  
**When** the dispatcher requests the order's history  
**Then** the system returns the initial creation event and all successful transitions in chronological order  
**And** each successful change has exactly one history event  
**And** rejected transitions have no history events  
**And** existing history records remain unchanged.

## GS-11 - Failed Delivery Increments Attempt Counter

**Related Rule:** BR-8

**Given** an order is in `IN_TRANSIT` status with `delivery_attempts = 0`  
**When** the dispatcher changes its status to `FAILED`  
**Then** the system returns HTTP 200  
**And** `delivery_attempts` becomes 1  
**And** the order remains assigned to its courier  
**And** the transition is recorded in history.

## GS-12 - Maximum Delivery Attempts Prevent Further Retry

**Related Rule:** BR-8

**Given** an order is in `FAILED` status  
**And** `delivery_attempts = 3`  
**When** the dispatcher attempts to change its status to `IN_TRANSIT`  
**Then** the system returns HTTP 409 with `MAX_ATTEMPTS_REACHED`  
**And** the order remains `FAILED`  
**And** the attempt counter and history remain unchanged.

## GS-13 - Concurrent Status Updates Cause Version Conflict

**Related Rule:** BR-9

**Given** an order is in `IN_TRANSIT` status  
**And** two dispatchers read the same order version  
**When** both attempt different status transitions concurrently using the same expected version  
**Then** only one update succeeds with HTTP 200  
**And** the other receives HTTP 409 with `VERSION_CONFLICT`  
**And** exactly one new history event is recorded.

## GS-14 - Unassigning Clears Courier Assignment

**Related Rule:** BR-10

**Given** an order is in `ASSIGNED` status with a courier assigned  
**When** the dispatcher changes the order status to `CREATED`  
**Then** the system returns HTTP 200  
**And** the order's `courier_id` becomes null  
**And** the courier's active order count decreases by one  
**And** the transition is recorded in history.

## GS-15 - Invalid Input Returns Validation Error

**Related Area:** Input Validation

**Given** a dispatcher submits a courier creation request with a whitespace-only name  
**When** the application validates the request  
**Then** the system returns HTTP 422 with `VALIDATION_ERROR`  
**And** no courier is created.

**Given** an order exists  
**When** the dispatcher submits an unsupported or empty order status  
**Then** the system returns HTTP 422 with `VALIDATION_ERROR`  
**And** the order status and history remain unchanged.

## GS-16 - Public Tracking Protects Customer Privacy

**Related User Stories:** US-08, US-10

**Given** an order exists with a valid tracking reference and private delivery information  
**When** a customer requests `GET /track/{reference}`  
**Then** the system returns HTTP 200  
**And** the response includes the reference, current status, and status timeline  
**And** it excludes recipient names, addresses, phone numbers, courier IDs, notes, and actor information.

**Given** a tracking reference does not exist  
**When** a customer requests that reference  
**Then** the system returns HTTP 404 with `ORDER_NOT_FOUND`.

**And** the web interface is available through `GET /`.

---

## Scenario Traceability Summary

| Scenario | Related Rule or Feature |
|---|---|
| GS-01 | BR-1 |
| GS-02 | BR-1 |
| GS-03 | BR-2, BR-3 |
| GS-04 | BR-2 |
| GS-05 | BR-4 |
| GS-06 | BR-4, BR-10 |
| GS-07 | BR-5 |
| GS-08 | BR-5 |
| GS-09 | BR-6 |
| GS-10 | BR-7 |
| GS-11 | BR-8 |
| GS-12 | BR-8 |
| GS-13 | BR-9 |
| GS-14 | BR-10 |
| GS-15 | Input Validation |
| GS-16 | Public Tracking, Privacy, Web UI |

## Verification Notes

These scenarios describe the expected behavior specified in the CourierTrack playbook. They must be reviewed against the implemented API and the automated test traceability matrix before final submission.

The business limits are defined centrally in the application configuration:
- `MAX_ACTIVE_ORDERS = 5`
- `MAX_ATTEMPTS = 3`

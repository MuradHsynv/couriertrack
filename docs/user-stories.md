
# CourierTrack - User Stories and Acceptance Criteria

## Overview

This document defines the ten main user stories (US-01 to US-10) for CourierTrack, a modular-monolith parcel delivery tracking application.

The system allows dispatchers to manage couriers and orders, update delivery statuses, and track delivery history. Customers can check parcel progress using a public tracking reference.

Each user story includes acceptance criteria that describe the expected system behavior.

---

## US-01 - Register and Manage Couriers

**As a** dispatcher,  
**I want to** register couriers and view their availability,  
**So that** I can assign delivery orders to available couriers.

### Acceptance Criteria
- A dispatcher can create a courier with a valid name and phone number.
- Newly registered couriers are active by default.
- A dispatcher can list all couriers and filter by active status.
- Empty or invalid required fields are rejected with HTTP 422.
- A courier can be deactivated only when they have no active orders.

## US-02 - Create a Delivery Order

**As a** dispatcher,  
**I want to** create a new delivery order,  
**So that** a parcel can enter the delivery workflow.

### Acceptance Criteria
- An order requires a recipient name, pickup address, and drop-off address.
- The system generates a unique reference beginning with `CT-`.
- Every new order starts with status `CREATED`.
- Creating an order adds an initial event to its status history.
- Missing or invalid required fields return HTTP 422.

## US-03 - Assign Orders to Couriers

**As a** dispatcher,  
**I want to** assign orders to active couriers,  
**So that** deliveries can be processed efficiently.

### Acceptance Criteria
- Only an order in `CREATED` status can be assigned.
- Only active couriers can receive new assignments.
- A courier can hold a maximum of five active orders.
- `ASSIGNED`, `PICKED_UP`, `IN_TRANSIT`, and `FAILED` count toward capacity.
- Assigning an order beyond the capacity limit returns HTTP 409 with `COURIER_AT_CAPACITY`.
- Assigning an order to an inactive courier returns HTTP 409 with `COURIER_INACTIVE`.
- Successful assignment changes the status to `ASSIGNED` and records a history event.

## US-04 - Update Delivery Status

**As a** dispatcher,  
**I want to** update the delivery status of an order,  
**So that** the system reflects its actual delivery progress.

### Acceptance Criteria
- The normal delivery flow is `CREATED -> ASSIGNED -> PICKED_UP -> IN_TRANSIT -> DELIVERED`.
- Status changes must follow the allowed transition matrix.
- Invalid transitions return HTTP 409 with `INVALID_TRANSITION`.
- `DELIVERED` is a terminal status and cannot be changed.
- Every successful status change creates exactly one history event.
- Rejected transitions do not modify the order or its history.

## US-05 - Handle Failed Deliveries and Retries

**As a** dispatcher,  
**I want to** record unsuccessful delivery attempts and retry eligible deliveries,  
**So that** failed orders can be handled consistently.

### Acceptance Criteria
- An order in `IN_TRANSIT` can transition to `FAILED`.
- Each transition from `IN_TRANSIT` to `FAILED` increases `delivery_attempts` by one.
- A `FAILED` order remains assigned to its courier and counts toward capacity.
- An order can return from `FAILED` to `IN_TRANSIT` while attempts are below three.
- Once three failed attempts have been recorded, another retry is rejected with HTTP 409 and `MAX_ATTEMPTS_REACHED`.
- A `FAILED` order can be cancelled.

## US-06 - Cancel or Unassign Orders

**As a** dispatcher,  
**I want to** cancel eligible orders or remove assignments,  
**So that** unnecessary deliveries do not occupy courier capacity.

### Acceptance Criteria
- Orders can be cancelled from `CREATED`, `ASSIGNED`, or `FAILED`.
- Cancellation is not allowed from `PICKED_UP` or `IN_TRANSIT`.
- `CANCELLED` is a terminal status.
- An `ASSIGNED` order can be unassigned by returning it to `CREATED`.
- Cancellation or unassignment clears the `courier_id` field.
- The courier's occupied capacity is released after cancellation or unassignment.
- Successful operations create history events.

## US-07 - View Complete Order History

**As a** dispatcher,  
**I want to** view the complete status history of an order,  
**So that** I can understand how a delivery progressed.

### Acceptance Criteria
- Every order has a history starting with its creation event.
- Every successful status transition appends exactly one history event.
- Each history event records the previous status, new status, actor, and timestamp.
- History events are returned in chronological order.
- Existing history entries are not edited or deleted.
- Failed transitions do not create history entries.
- A missing order returns HTTP 404.

## US-08 - Public Parcel Tracking

**As a** customer,  
**I want to** check my parcel status using a tracking reference,  
**So that** I can monitor delivery progress without contacting the dispatcher.

### Acceptance Criteria
- Customers can look up orders through `GET /track/{reference}`.
- The public response includes the reference, current status, and status timeline.
- The public response does not expose recipient names, pickup addresses, drop-off addresses, phone numbers, courier IDs, dispatcher notes, or actors.
- An unknown reference returns HTTP 404.
- The web interface provides a public tracking section.
- Customers can view tracking information without accessing internal order details.

## US-09 - Deactivate Couriers Safely

**As a** dispatcher,  
**I want to** deactivate couriers who are unavailable,  
**So that** they cannot receive new assignments.

### Acceptance Criteria
- A dispatcher can change a courier's active status.
- A courier with one or more active orders cannot be deactivated.
- Active orders include `ASSIGNED`, `PICKED_UP`, `IN_TRANSIT`, and `FAILED`.
- Attempting to deactivate a courier with active orders returns HTTP 409 with `COURIER_HAS_ACTIVE_ORDERS`.
- A courier without active orders can be deactivated.
- Inactive couriers cannot receive new order assignments.

## US-10 - Monitor System Health and Audit Activity

**As a** system operator,  
**I want to** monitor application health and important system events,  
**So that** I can identify failures and investigate operational problems.

### Acceptance Criteria
- The application provides a `GET /health` endpoint.
- A successful database health check returns HTTP 200.
- An unavailable database causes the health endpoint to return HTTP 503.
- The application produces structured JSON logs.
- Requests include an actor identifier through the `X-Actor` header, defaulting to `system`.
- Responses include an `X-Request-ID` header.
- Logs do not expose private addresses, recipient names, or phone numbers.

---

## Requirements Traceability

| User Story | Main Feature | Related Rules |
|---|---|---|
| US-01 | Courier registration | Input validation |
| US-02 | Order creation | BR-7 |
| US-03 | Order assignment | BR-1, BR-5 |
| US-04 | Status transitions | BR-1, BR-2, BR-3, BR-7, BR-9 |
| US-05 | Failed attempts and retries | BR-5, BR-8 |
| US-06 | Cancellation and unassignment | BR-4, BR-10 |
| US-07 | Immutable status history | BR-7 |
| US-08 | Public tracking and privacy | Public API contract |
| US-09 | Courier deactivation | BR-6 |
| US-10 | Health and structured logs | Health and logging contract |

## Notes

These user stories define the intended system behavior based on the CourierTrack project playbook. Implementation and automated test coverage must be verified against the team's actual code before final submission.

# CourierTrack - C4 System Context Diagram

## Purpose

This diagram describes CourierTrack's boundary and its relationships with the people who use or support the parcel delivery workflow. It represents the intended design defined in the team playbook, not a verified production deployment.

## System Context (C4 Level 1)

```mermaid
flowchart LR
    dispatcher["Dispatcher<br/>Registers couriers and orders; assigns parcels and records status changes"]
    courier["Courier<br/>Collects, transports and delivers parcels"]
    customer["Public Customer<br/>Checks parcel progress using a tracking reference"]
    system["CourierTrack<br/>Parcel delivery management and tracking system"]

    dispatcher -->|Uses dispatcher web UI and HTTP API| system
    courier -.->|Delivery progress reported to dispatcher| dispatcher
    customer -->|Uses public tracking web page and reference lookup| system
    system -->|Shows current status and privacy-safe history| customer
```

## Scope and Relationships

- **Dispatcher:** Uses internal order and courier operations, including creation, assignment, lifecycle updates, cancellation, and history lookup.
- **Courier:** Performs physical deliveries. The playbook does **not** define a separate authenticated courier portal or mobile application. The dashed connection indicates operational communication with the dispatcher, not a direct software integration.
- **Public Customer:** Looks up a parcel by its `CT-` reference using the public page and `GET /track/{reference}`.
- **CourierTrack:** Provides a FastAPI backend and a lightweight HTML/CSS/JavaScript UI. Internal order details are separate from the public tracking response.

## Privacy and Scope Notes

The public response includes the tracking reference, current status and a status timeline. Recipient names, addresses, phone numbers, courier IDs, dispatcher actors and free-text notes must not be exposed in the public tracking view.

GPS/maps, payment services, real SMS/email notifications, full JWT/OAuth authentication, and external message queues are out of scope for this project.

## Reference

CourierTrack Complete Team Playbook: Sections 1, 2, 4, 6 and 11 (Step 5, C4 diagrams).

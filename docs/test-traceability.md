# Test traceability

This matrix maps the CourierTrack playbook's business rules and acceptance scenarios to the planned pytest suites. The transition matrix covers all 49 source and destination pairs. The remaining cases exercise individual rules, concurrency, validation, and public tracking.

| Rule ID | Scenario ID | Scenario Title | Automated Test Function |
| --- | --- | --- | --- |
| BR-1 | GS-01 | Legal status change succeeds and appends one history event | `tests/hard_part/test_transition_matrix.py` (allowed pairs) |
| BR-1 | GS-02 | Illegal status change leaves state and history intact | `tests/hard_part/test_transition_matrix.py` (forbidden pairs) |
| BR-2, BR-3 | GS-03 | Delivered order cannot return to transit | `tests/hard_part/test_business_rules.py::test_delivered_is_terminal` |
| BR-2 | GS-04 | Cancelled order has no outgoing transition | `tests/hard_part/test_business_rules.py::test_cancelled_is_terminal` |
| BR-4 | GS-05 | Cancellation after pickup is rejected | `tests/hard_part/test_business_rules.py::test_no_cancel_after_pickup` |
| BR-4, BR-10 | GS-06 | Cancellation before pickup frees courier capacity | `tests/hard_part/test_business_rules.py::test_cancel_frees_capacity` |
| BR-5 | GS-07 | Failed orders count toward capacity and concurrent assignments respect the limit | `tests/hard_part/test_business_rules.py::test_capacity_limit`<br>`tests/hard_part/test_concurrency_races.py::test_capacity_race` |
| BR-5 | GS-08 | Assignment to an inactive courier is rejected | `tests/hard_part/test_business_rules.py::test_inactive_courier` |
| BR-6 | GS-09 | A courier with active orders cannot be deactivated | `tests/hard_part/test_business_rules.py::test_deactivate_blocked_with_active_orders` |
| BR-7 | GS-10 | History is complete and ordered, and rejected changes append zero events | `tests/hard_part/test_business_rules.py::test_history_complete_and_ordered` |
| BR-8 | GS-11 | Moving from in transit to failed increments the attempt count | `tests/hard_part/test_business_rules.py::test_attempts_counter` |
| BR-8 | GS-12 | The configured attempt limit blocks another retry | `tests/hard_part/test_business_rules.py::test_max_attempts_blocks_retry` |
| BR-9 | GS-13 | A concurrent order update loses with `409 VERSION_CONFLICT` | `tests/hard_part/test_concurrency_races.py::test_simultaneous_updates` |
| BR-10 | GS-14 | Unassigning an order clears its courier | `tests/hard_part/test_business_rules.py::test_unassign_clears_courier` |
| Input validation | GS-15 | Invalid statuses and blank courier names return HTTP 422 | `tests/hard_part/test_business_rules.py::test_garbage_status_rejected`<br>`tests/integration/test_api_smoke.py::test_create_courier_empty_name_returns_422` |
| US-08 | GS-16 | Public tracking omits private data and returns HTTP 404 for an unknown reference | `tests/integration/test_api_smoke.py::test_public_tracking_hides_private_data`<br>`tests/integration/test_api_smoke.py::test_public_tracking_unknown_reference_returns_404` |
| US-08 | GS-16 | The web UI serves CourierTrack HTML | `tests/integration/test_api_smoke.py::test_web_frontend_serves_html` |

US-10 covers `/health` and structured logging. Section 12.2 checks `/health` at the sprint checkpoint.

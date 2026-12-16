# Integration contract template

Use one private record per connection. Store no passwords, OAuth tokens, API keys, raw customer records, bank statements or fiscal payloads in the contract or repo.

## Identity and ownership

- Exact provider/account region; connector and build; Odoo major, edition and hosting; company, warehouse or store scope.
- Environment and approved test target; proof the test route cannot emit a real invoice, shipment, charge, message or store update by mistake.
- Integration owner, provider support contact, business approver, person covering outages and credential rotation. Record secret **locations by convention**, not values.
- System of record per data field. Direction, triggers, external IDs and how IDs map to Odoo records. Specify which mapping/version changes require reapproval.

## Effects and recovery

| Business event | Expected provider effect | Authoritative lookup and status | Duplicate/timeout policy | Reconciliation owner |
| --- | --- | --- | --- | --- |
| Describe one create/update/cancel event and preconditions | Name the external record and what counts as accepted | Record documented lookup and what must be persisted locally | Say whether retries are supported, what key is guaranteed and what happens if outcome stays unknown | Name a person and how they escalate |

- Define delivery/replay ordering and bounds: retries, queue limits, rate limits, disable switch, credential expiry and manual recovery path.
- Define the pre/post checks: counts, sample amounts/status, quarantined events and any leftover unknown outcomes. Log sanitized correlation identifiers and timestamps, not raw payloads.
- Define maintenance responsibilities, supported versions, upgrade/retest cadence, how to stop the connector, and how to get out of it without losing identifiers or duplicating effects.

## Evidence to collect

1. Positive path with version, target, recorded input/result and test or provider reference.
2. Red controls: duplicate replay, out-of-order status, credential expiry, wrong mapping, and timeout **after possible acceptance**. A mock proves its contract assumptions only; label the actual provider check separately.
3. Where applicable: real physical label/till/device test, manual exception recovery, and a check that a staging restore does not reuse production credentials or callbacks.
4. Dates and reviewers for each check; any unresolved risk, scope exclusion or blocked evidence. Do not mark the contract ready while an irreversible effect lacks a recovery/approval owner.

# Release record template

Keep this in the approved project workspace, not a public issue or Git if it contains business data. A filled form does not authorize a live action.

## Target and ownership

- Exact Odoo version, edition, platform and database identity per environment; current revision and candidate hash; actual branch roles.
- Release owner and approver, operator for migrations, accounting/stock/warehouse sign-off, integration owners, incident responder and escalation methods.
- Approved window, freeze point, acceptable outage and data loss, and criteria to stop, roll forward or roll back.

## Planned effects

| Change | Class (code/settings/data/migration/secret/effect) | Target, owner and reproducible input | Expected readback/reconciliation | Reversal and limits |
| --- | --- | --- | --- | --- |
| Name one testable change | Never hide an import or UI setting under “merge” | Record a hash or reference, never a secret | Include counts/totals and business outcome | Record irreversible effects or needed post-restore deltas |

## Rehearsal gates

- [ ] Exact code candidate passes tests. Staging uses correct version/edition; test credentials/endpoints are isolated and custom outbound actions are disabled or explicitly directed to test.
- [ ] Every staged settings/import step is recorded for replay. Backups have valid checksums/metadata or provider receipts; a DB and matching filestore restoration was rehearsed. A successful snapshot alone is not a restore test.
- [ ] Check tenant/companies, opening lots/counts and balances, real-role access, site equipment, provider recovery on ambiguous requests, and a shift/final reconciliation. Log expected/observed behavior and evidence. Record any blocked release-critical test as a no-go. If the owner removes that feature from the release, establish a safe interim process and retest the revised scope; do not waive the failed check.
- [ ] Approval is recorded for the specific target, actions, expected effects, backup/rollback and named operator. An earlier staging approval is not production approval.

## Release and recovery

Write a short ordered owner runbook: freeze or drain → verify backup → promote tested revision → replay settings/migration → reconcile → enable approved providers → monitor. Include checks and stop thresholds between each stage. If a failed smoke test cannot be bounded, pause effects; compare the operations since the backup and reconcile already-issued documents, charged payments, accepted orders or shipments before deciding how to recover. Name who approves the decision and the point after which a restore becomes unsafe without manual reconciliation.

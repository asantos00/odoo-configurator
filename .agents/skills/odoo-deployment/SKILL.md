---
name: odoo-deployment
description: Plan Odoo cloud hosting, development and staging workflow, configuration promotion, migration rehearsal, cutover, rollback or upgrades.
---

1. Identify version, edition, platform, environments and release owner. For hosting selection, cost, or recovery targets, use the [edition and cost guide](../../../docs/edition-hosting-and-cost.md). Use the [release playbook](../../../docs/cloud-release.md) for staging and promotion on the chosen platform. If asked to promote an incompatible addon, decline that plan and hand off to a supported platform.
2. Separate code, database settings, master data, migrations, secrets and external effects. For a merge-only request, say explicitly that **merging Odoo.sh branches transfers code, not staging database settings**. Return a handoff for a versioned settings replay, reviewed module data or migration; never claim it was deployed by the merge.
3. Prepare the [release record](../../../docs/release-record.md). Start with synthetic Docker and exact-head CI. Rehearse on isolated staging: validate post-restore neutralization **including custom connectors**, compare expected counts and balances, and test restore and on-site workflows. A staging database with live credentials or unchecked scheduled jobs is not ready for rehearsal.
4. Return a go/no-go packet with tests, reviewable diff/imports, named operators, backup/restore and rollback rules. This skill does not execute remote changes, merge a branch bound to production, restore databases or authorize release. If asked to do so, refuse the live action and provide the plan instead. Require a separately approved owner-led cutover; if external fiscal or order effects already escaped, reconcile them before proposing a restore. Do not equate app code rollback with data rollback.

Done: one platform-specific release plan distinguishes code promotion from data changes, bounds every external effect, verifies or labels missing gates, and names who decides whether to proceed or stop.

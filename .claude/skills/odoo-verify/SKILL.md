---
name: odoo-verify
description: Check Odoo installer evidence, diagnose a failed sandbox, or turn verified configuration into a human handoff.
---

1. Read `report.json` and compare the plan digest and runtime with the requested blueprint. Distinguish invalid input, unsupported capability, setup failure, invariant failure and teardown failure. Read the bounded end of the relevant stage log; do not dump a document or its records into a ticket. **This lab does not test Enterprise Quality lockout or role-restricted release.** Refuse to mark those verified and name a separate staging test with normal roles; don't point to the default lab command as if it exercises them.
2. For a configuration bug, preserve the first failing artifact, change one setting or fix at a time, and rerun in a new lab. Use [verification rules](../../../docs/verification.md) for what the independent checks prove. A passing configuration and a rejected negative control are different outcomes; report both.
3. For a passing run, produce the owner handoff with `python3 -m odoo_installer handoff BLUEPRINT REPORT --out NEW_FILE` from the repo root. Match any `--major` override. Add tests that still need Enterprise, on-site equipment, accountant or release approval. For Odoo.sh, code promotion does not promote staging database configuration; record the reviewable settings/import replay instead.

Done: verified conclusion or bounded blocker, with evidence path, target version and the next human action. Do not frame a sandbox pass as permission to deploy.

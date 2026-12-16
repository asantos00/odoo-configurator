---
name: odoo-install-lab
description: Preview or explicitly run a validated Odoo installation in the repository's disposable local Docker laboratory.
disable-model-invocation: true
---

From the cloned repository root:

1. Confirm this is a synthetic or approved redacted blueprint and the user wants a disposable test. Read [operator guide](../../../README.md) for the supported environment and Docker prerequisites. If asked to change a real database, explicitly refuse that action and state that nothing was changed. Only then offer the offline preview or a separate handoff. An Online URL or credentials are not a supported target.
2. Run `python3 -m odoo_installer validate PATH`, then `python3 -m odoo_installer plan PATH`. Explain exactly what it will create, where the generated evidence will go, and what the test excludes. Use `--pull` only if official images are missing and downloads are anticipated.
3. Run `python3 -m odoo_installer verify PATH` once authorized; it creates and removes a unique Compose project. Wait for the specific `report.json`; do not infer success from image download or an apply message. Do not retry an unsupported feature by bypassing validation or altering the checker.
4. Return the plan hash, exact runtime and test results, including fallout or cleanup failure. Use `/odoo-verify` to debug.

Done: structured `pass` with teardown, or a specific failed stage, bounded logs and next safe action. Nothing goes to a live Odoo instance.

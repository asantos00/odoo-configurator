---
name: odoo-integrations
description: Scope, design, or test Odoo provider integrations for fiscal documents, DPD, PrestaShop, bank feeds, payment, POS hardware, email and OCR.
---

1. Identify the exact provider, account region, connector name/version, Odoo version/edition/hosting and owner. Use [the provider playbooks](../../../docs/provider-integrations.md). Route unfamiliar providers or connector comparisons through [odoo-research](../odoo-research/SKILL.md) before writing a contract. Treat listings as capability claims, not compatibility or acceptance evidence. If the necessary module cannot run on the chosen host, say so and hand off to a supported setup before proposing wiring.
2. Define who owns each field, IDs, timings, lifecycle, reconciliation and who handles failures. Prefer a tested native integration, then a maintained compatible connector, then custom code only for a proved gap. Capture it in [the integration contract](../../../docs/integration-contract.md).
3. Design tests with verified test tenants, isolated credentials, redacted/synthetic data, and side effects disabled unless explicitly part of an authorized test. Test replay, partial success, credentials expiry and provider failure. A timeout after sending a fiscal document or shipment request means **outcome unknown**: refuse a blind retry, reconcile with the provider first, and use manual review if the outcome cannot be proven. An external reference is not proof of idempotency.
4. Return the contract, operator acceptance checklist, and exactly what was documented, verified or remains blocked. Never ask for secrets in chat or run a command that connects, sends, issues, imports, pays, cancels or changes live systems. This is a guidance and rehearsal skill, not an integration adapter. Hand cross-system go-live to [odoo-deployment](../odoo-deployment/SKILL.md).

Done: each integration has a versioned contract, test evidence or explicit unknowns, and a named human for reconciliation and live release. A passing mock does not verify a provider or a physical device.

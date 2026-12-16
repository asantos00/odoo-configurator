# Verified factory installer

Status: implementation contract. Deliver one reviewable slice: requirement → declarative factory plan → isolated apply → independent state/workflow verification. Do not mix in hosted writes, proprietary connectors, or a generic agent platform.

## Units and gates

1. Define a strict versioned plan, pure offline preview, and owner interview gate. Fast acceptance: valid fixtures load; duplicate identifiers, missing references, unsafe targets and ambiguous measurements fail before Docker.
2. Add a sandbox-only Docker runner with a disposable project per trial and no egress or host mounts. Apply configuration through the Odoo ORM, repeat on the same DB, and require a no-write replay. Explicitly refuse drift instead of silently reconciling existing data.
3. Independently query Odoo's persisted configuration and exercise PO → held lots → FEFO → manufacturing → held output → CRM/SO → delivery → draft invoice, with consumptions and lot genealogy. Discard probe transactions. Negative controls: no configuration, changed FEFO, wrong BoM, missing physical release. Capture actual failures and cleanup.
4. Add project-scoped Claude Code skills, version/edition sources, interview guide, Odoo patterns, software/scale rules and operator walkthrough. Keep customer data/credentials outside the repo; no settings auto-grant Docker/shell or Odoo login. Hosted model and novice-user tests are separate from runtime automation.
5. Run fast tests before live Docker tests. Test both supported major versions where images are available, actual-arm64 locally; disclose exact gaps. Install CI with known-good and negative controls. Publish branch/PR rather than merge or deploy. Approval to create the repo is not authority over a live Odoo environment.

## Acceptance

A report claims success only with image/version identity, fixture digest, check results, and teardown. A sandbox report is not evidence for fiscal issuance, physical peripherals, legal release rules, Enterprise UI parity, or a novice configuring the entire ERP. Shipping proof: local fast suite plus Docker scenario, controls, review, and exact-head GitHub Actions when available.

# What a verification report proves

**Scope:** the factory installer creates the requested warehouse, catalog and recipe in a clean Community DB, and preserves inventory/lot invariants when the production route runs. Claim level: real sandbox Odoo, not the live factory and not full agent competence.

## Positive and rejection checks

- Exact target major and Portuguese chart, stable product/partner/recipe references, observed costs/prices, inbound and manufacturing route, FEFO, work order dependencies, no duplicate product codes, and no outbound mail server.
- Fresh apply followed by unchanged exact replay. Independent readback rejects a missing digest and changed data rather than accepting a successful create reply as proof.
- Real PO receipts put quantities in an incoming hold and release the exact lot. The earlier receipt has a later removal date; the later receipt is actually reserved. A manufacturing order uses released lots, finishes its work orders, and places output in finished hold. A delivery cannot reserve it until released. The sold lot links back to supplier receipts, post-delivery stock is correct, the CRM opportunity is won, and the customer invoice stays draft.
- Red controls on the unchanged inputs: no installation, removal strategy disabled, changed BoM quantity, and disabled incoming hold. Each must fail for the intended reason; an unrelated crash is not a successful rejection. Re-read state after the controls. Verification rolls back probe transactions; teardown removes the project and confirms no remaining scoped resources.
- Offline red controls: duplicate JSON keys/IDs, impossible quantities/units, invalid supplier, unsafe target, remote Docker and Compose host-mount/network/ports mutations.

## Evidence and operator validation

From the root run `python3 -m unittest discover -s tests -v`. Then `python3 -m odoo_installer verify examples/factory.json --out .artifacts/case-name`. Use `--major 20` for a separate version check. `report.json` identifies the images, plan hash, stages and controls. Filter artifact excerpts to the broken check. Expected rejections live in the verifier/runner, not a document the interviewing skill can adjust to make a run green.

One passing factory contract is not proof of Enterprise, multiple warehouses, actual hardware, production permissions, throughput levels, taxable documents, migration readiness, or all variants. Hosted prompt checks, if run, prove observed responses in tool-disabled cases only. Before live use, a person uninvolved in building it should replay one approved representative flow, report minutes and interventions, and reconcile with expected records. Critical operational or fiscal exceptions are human acceptance gates.

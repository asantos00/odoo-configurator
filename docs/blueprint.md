# Factory blueprint v1

Copy [the synthetic example](../examples/factory.json) into `.workspace/` and edit the copy. The authoritative validator is `odoo_installer/spec.py`; unknown keys fail. The blueprint configures one legal company and one warehouse in a disposable Community DB. It does not configure actual food-safety parameters or certified invoicing.

| Field | Contract |
| --- | --- |
| `schema`, `target` | `schema: 1`; `sandbox`, `community`, 19 or 20 only. `--major` explicitly retargets a lab run; evidence then uses the changed plan digest. |
| `company`, `warehouse` | PT/EUR lab; both holds enabled and FEFO. Sandbox locations implement route isolation; no release ACL. |
| `partners` | Stable lowercase `id`, name, role `supplier` or `customer`. No real customer addresses or bank data here. |
| `products` | Stable lowercase `sku`, name, `material` or `finished`, `kg` or `unit`, price and expiry/removal days. `supplier` is a known supplier ID for materials; `null` for finished goods. All lab SKUs are lot-tracked. Prices in this sample are synthetic. |
| `recipes` | Exactly one BoM per finished product. `components` maps material SKUs to amounts; no nested BoMs. Ordered `operations` with stable per-recipe IDs, names and positive minutes. |
| `acceptance` | One recipe and customer, one expiring ingredient to challenge FEFO, and make/ship quantities. Ship less than make. The recipe is configured for every product, but the live acceptance exercises this selected recipe. |

Use stable IDs, not user-facing labels, for relationships. Change an ID only as a versioned design choice; this installer treats a changed blueprint as a new sandbox, not an update to a production Odoo database. Use whole unit quantities and at most two decimals. An acceptance quantity that forces an unsupported component rounding case is rejected rather than silently rounded.

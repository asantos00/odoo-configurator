---
name: odoo-design
description: Choose Odoo configuration patterns, assess editions and addons, or write a validated sandbox blueprint from confirmed requirements.
---

1. Identify the exact major, edition, hosting and allowed environment. Read [source and platform rules](../../../docs/sources.md). For edition fit or licence estimates, use the [edition and cost guide](../../../docs/edition-hosting-and-cost.md). Use [odoo-research](../odoo-research/SKILL.md) for an unfamiliar workflow, a disputed platform claim or an addon candidate. Never infer Enterprise or Online parity from the Community lab. If the known host categorically cannot run what was requested (for example a Python addon on Odoo Online), lead with that blocker and hand off to a supported setup or a native alternative. Finish that decision before interviewing about optional refinements.
2. Compare native workflow, native settings/imports, Studio, maintained addon, then custom code. Use [the Odoo pattern library](../../../docs/odoo-patterns.md) for units, FEFO, holds, buying, MRP, labels, POS, fiscal integration and migration. Record the cheapest option that meets the user's negative case, its operational cost, and the evidence or gap.
3. For the supported single-company factory slice, create a JSON blueprint outside Git using [the example](../../../examples/factory.json). Run `python3 -m odoo_installer validate PATH` from the repo root. Keep undefined real prices, recipes, approvals and product decisions unresolved. For unsupported features, deliver a design and acceptance test, not invented schema fields.
4. Return the plan or concept, key alternatives rejected, version-specific sources and one check that would falsify each critical choice. Present the offline preview before an explicit lab installation. Record a named human for live releases and fiscal actions.

Done: the proposed design matches the confirmed behavior, labels assumptions and unverified capabilities, and either validates or names the precise gap. Read [software and scale rules](../../../docs/software-practices.md) before proposing a custom module.

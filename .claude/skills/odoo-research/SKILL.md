---
name: odoo-research
description: Research unfamiliar Odoo setups, evaluate addon or connector candidates, or find authoritative implementation and test patterns for the exact major and hosting.
---

1. Confirm the business outcome, Odoo major, edition and hosting. Frame the exception that would make standard behavior insufficient. For unfamiliar processes or versions, run `python3 -m odoo_installer research TOPIC --major N --hosting online|sh|self-hosted` from the repo root, choosing one hosting value. Use generic terms only. The command routes to sources offline; it does not verify a claim.
2. Follow [the research method](../../../docs/odoo-research.md): versioned docs → matching addon code/tests when needed → provider contract and target proof. Use [implementation precedents](../../../docs/setup-precedents.md) to find alternative designs, not to infer standard capabilities. If a link is blocked, find an authoritative alternative or record the unresolved check.
3. For an addon, module or external connector, use [the engineering and qualification guide](../../../docs/connector-engineering.md). Verify the technical name, exact build/major, licensing, dependencies, maintenance, hosting and upgrade path. An Apps listing, default branch, or migration pull request is not a verified release. If the matching merged module or qualifying release artifact is missing, classify it unverified first and hand off to release/source qualification; do not present it as install-ready. Do not copy proprietary addons or install anything while researching.
4. Return a short comparison (native, extension, or unresolved), with linked passages, version, edition, confidence and a positive and negative check. Use `/odoo-integrations` for provider contracts and `/odoo-design` for a testable blueprint. Anything not exercised remains documented, precedent-only or unverified. If research tools are unavailable, cite the starting points rather than invent results.

Done: the owner can see which option fits, which source supports it, which facts are unknown, and the next test. No production access, scraping restricted content, or connector installation is needed for research.

# Factory pack: release evidence

All rows use a synthetic blueprint and the repository's real `verify` path. Each run checked Compose isolation, applied twice, observed no writes on exact replay, read actual configured records, executed and rolled back the workflow, rejected four negative controls, and confirmed teardown. Runtime image IDs are abbreviated here; `report.json` supplies complete digests.

| Fixture | Local runtime | Result |
| --- | --- | --- |
| `factory.json` | Odoo `19.0-20261203` arm64 (`2742054ad7f2`) | Made 100, shipped 60, left 40; FEFO selected the later receipt's earlier-removal lot; draft invoice €288. |
| `factory.json` retargeted to 20 | Odoo `20.0-20261215` arm64 (`38d521824300`) | Same quantities and genealogy; independently proved both holds and draft invoice. |
| `factory-small.json` | Odoo `20.0-20261215` arm64 (`38d521824300`) | Different names, SKU IDs, quantities and work-order sequence; made 30, shipped 14, left 16. |

Odoo 20 exposed differences the lab caught before passing: typed config-parameter APIs, removal of the global manufacturing dependency toggle and strict BoM consumption setting, and `uom_id` normalization. The final v20 proof verifies actual consumption quantities. It does not claim that v20 enforces the removed v19 strict setting.

A tool-disabled Claude Code design smoke produced a fourth blueprint from a synthetic owner brief. An independent check confirmed the JSON matched the brief. Its first sandbox run exposed that the shorter-dated test lot's removal date could already have passed, triggering an Odoo 20 confirmation. After fixing the fixture construction (without bypassing the warning), the **same generated blueprint** passed: made 40, shipped 21, left 19, draft subtotal €136.50. The variant fixture now covers a two-day removal offset.

CI runs the same three committed fixtures plus structural, safety and handoff tests. Its downloadable evidence is generated from synthetic inputs. Prompt smoke records are separate: they exercise Claude Code's first-response decisions without tools, so they cannot prove full configuration, agency, or novice usability.

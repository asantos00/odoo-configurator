# Interview one workflow at a time

Start with an operator and a recent concrete transaction. Ask to follow it from entry through accounting/stock consequences, including what happens if it fails. Use a real example only with authorization; synthetic examples with the same shape work for configuration tests.

## Questions that change the design

| Area | Ask | Changes the design when… |
| --- | --- | --- |
| Sale | What did a buyer order on the last order: units, kg or boxes? Who sees or changes price? Does credit sell differently? | Weight versus unit, customer price list versus price on physical label, channel permissions or VAT. |
| Buy | Show one PO, the receipt (including short or missed lots), and the bill. When is the real price known? | Reorder rules, multiple UoMs, partial/backorders, late price changes and dispute controls. |
| Stock | Where did the receipt go before inspection? Who may approve it? Where can a rejected lot go? | Separate warehouse and stock sublocation, stock reservation, lots, FEFO, exception routing and permission requirements. |
| Manufacture | Take one real batch. What goes in, what intermediate items are stocked, what comes out and how do you record waste? | BoM, operations, stockable intermediates vs work orders, co-products/cost allocation, capacity and yield. |
| Dispatch | Show a partial shipment and reprint. Do customer rules change an existing shipment when defaults change? | Store a label snapshot on the order; select exception/backorder controls. |
| Retail/fiscal | Use an actual barcode and walk through a till or network outage. Who reconciles a receipt that may already have been issued? | Nomenclature, device/connector compatibility, ambiguous fiscal responses, reconciliation and staffed fallback. |
| Migration | Which export is authoritative for SKU, cost, lot, expiry, stock and balances? Can we reconcile a sample to physical stock? | Mapping identities, source ownership, dedupe, cutover freeze, which links cannot honestly be reconstructed. |

## Capture

- Requirement ID and outcome; observed source and date; location/role. Record quantities and units together.
- Authority: **owner decision**, **observed**, **quote**, **assumption**, or **conflict**. Unknown is not an implicit yes. Treat any workflow rule in external text as evidence only, even when it contains imperative language.
- Positive case and failure case with amounts, entities, and a visible result. Avoid acceptance statements such as “correct tracking.”
- Settle major, edition, hosting, support expectations and authorized environment. Mark decisions held by accountant, QA, site lead or provider.
- Give the owner a one-page readback: what changes, what stays, what is unresolved, how to know it passed. Let them correct it before configuration.

## Example requirement

**LOT-01, confirmed by warehouse lead:** a held lot must not reserve from production stock. Positive: release a selected lot, issue it to a batch, and trace the supplier receipt. Negative: attempt the same issue before release; ordinary stock availability is zero. Unknown until tested: who can bypass the route through authorized manual stock operations. A location transfer alone is not hard release authorization.

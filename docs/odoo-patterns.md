# Odoo implementation patterns

Apply a pattern only after the owner confirms the business rule. Labels describe type of evidence, not categorical product promises. Use [source rules](sources.md) to check version or edition, and [the lab boundary](verification.md) to see which patterns are executed.

## Sales, purchasing, inventory

| Problem | Start here | Avoid / prove |
| --- | --- | --- |
| Same item sold by unit, kg or box | Define commercial unit and stock unit. Use conversions only inside a true common UoM category; variable-weight and two real ways of stocking can justify distinct SKUs and a conversion/packaging process. | A fixed box-to-kg conversion for variable weight. Prove an order, delivery, price per unit and an inventory count reconcile across formats. |
| Customer prices, price lists, label prices | Use native price lists for sales by customer/product/quantity. Treat prices printed on a label as a separate requirement. | Reusing sales price silently for labels. Test effective dates, currency/tax, customer defaults and overrides with the sales lead. |
| Replenishment vs. make/buy-to-order | Use orderpoints for routine buffer stock. Use MTO only when demand must trigger and link a procurement or manufacture chain. | Enabling both by habit; test missing demand, a partial receipt, cancellation and open RFQs at threshold. Orderpoint policies and OCR are advisory, not executed by the factory pack. |
| Vendor bill differs from receipt | Standard PO/receipt/bill matching is a starting point. Add approval policy when exception status must prevent posting. | Treating the exception flag as a hard payment lock. Test edited quantities, partial receipt and bill blocked or explicitly authorized. |
| Warehouses vs locations | A distinct site and replenishment flow may need a warehouse; bins, cold rooms and inspection holds are typically locations. | Adding warehouses to model shelves; using a held sublocation under a reservable parent. Check stock availability per site, transfers and ownership. Pack supports one warehouse. |
| FEFO and traceability | Track lots on storable products, set expiry and usable removal dates, set strategy, and trace both directions; FEFO uses removal date, not just receipt order. | Assuming an expiration field blocks shipment. Test two receipts in opposite removal order and trace raw to all relevant shipments. |
| Incoming and finished hold | Receive to a separate input location, release via a separate transfer; manufacture via component pick, production and a separate finished release. Keep holds outside the reservable stock tree. | Labeling something “quarantine” without a reservation test. Manual transfers may bypass route discipline; role-restricted release and failed-Quality blocking are not proven by a hold. |

## Manufacturing and quality

| Problem | Start here | Avoid / prove |
| --- | --- | --- |
| Steps vs intermediate stock | Use operations if a step only records workflow/time. Use a stockable intermediate if it is independently stored, counted, released, or branched into multiple sale units. | Duplicating SKUs for every step without a stock reason. Verify partial completion, later split, material units, actual yield and genealogy. Pack executes one recipe's work-order sequence with no intermediate BoMs. |
| Yield, waste, by-product and actual cost | Record planned BoM vs actual component quantities, employee/work-center timing and agreed cost allocation. Use by-products when independently tracked outputs consume a share of value. | Equating standard product cost or an estimate with actual valuation. Reconcile one actual batch and timing of late purchase prices with finance. |
| QC at receipt or work order | In Enterprise staging, evaluate quality control points, measurement tolerances and failure locations. Separate release authority policy from the presence of a check. | Claiming a failed check necessarily locks a lot company-wide. Test receipt, shipment, manufacturing issue, transfer and unauthorized release with representative roles. Community lab proves location/reservation only. |

## Extensions, equipment and cutover

| Problem | Start here | Avoid / prove |
| --- | --- | --- |
| Customer label rules | Define rule priority and snapshot resolved instructions at confirmation. Use stable rule IDs and keep propagation through split/backorder/reprint explicit. | Dynamic reprints from new defaults, merging unlike labels for the same SKU, and assuming one printer format works for all sites. Use a maintained addon only after native alternatives fail. |
| Weighted barcodes and POS | Decode the real scale label; distinguish weight-encoded and price-encoded patterns. Test the same product at both tills and validate user permissions. | Claiming a standard test barcode proves scale/printer/credit support. Verify offline/fiscal fallback on site with a named responder. |
| TOConline or fiscal service | Certified issuer stays authoritative. Store correlation, lifecycle status and evidence. After an ambiguous timeout, reconcile before retry; do not assume an external reference is an idempotency key. | Live emission, blind retries, unsupported legal advice. Require a vendor-approved, non-fiscal test route and accountant sign-off. |
| Carrier/e-commerce | Buy/verify a supported connector and define catalog/price/stock system of record, direction and lag. Test duplicate replay, returns, status changes and authentication expiry. | Multiple writers racing or promising a connector feature not shown in the sandbox. Never use live orders to discover behavior. |
| Migration and rollout | Use stable external IDs, clean references, snapshot source counts and values, rehearse and reconcile stock/lots/balances, then have a named owner run cutover/rollback. | Uploading on top of unexplained differences, assuming staged database edits deploy with a Git merge, and importing historic invoices as new live fiscal events. |

Read [software and scale rules](software-practices.md) before extending models, APIs, connectors or bulk tooling.

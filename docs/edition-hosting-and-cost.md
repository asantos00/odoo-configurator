# Choose an Odoo edition, hosting platform, and operating budget

Use this guide to compare options before committing to a licence or infrastructure. Record the target Odoo major, country, required workflows and add-ons, seat roles, and recovery targets. If a must-have is unverified, name the evidence needed to clear it.

## 1. Rule out incompatible options

| Option | Licence and hosting | Decision boundary |
| --- | --- | --- |
| **Community, self-hosted** | Open-source core with no Odoo per-seat fee. Budget for infrastructure, operations, upgrades, and any paid add-ons. | Core sales, purchasing, inventory with lot tracking, manufacturing, and POS are available. For the official Barcode app, Shop Floor, Quality, or full Accounting suite, assess Enterprise or prove an alternative on the exact Community version. |
| **Enterprise, Odoo Online** | Hosting included in the applicable Online subscription. One App Free has a one-app limit. Standard, where offered, is Online-only; Custom can also use Online. | Online cannot run custom server add-ons, even on Custom. Evaluate native workflow or Studio only if it meets the requirement. |
| **Enterprise Custom, Odoo.sh** | Enterprise subscription **plus** Odoo.sh hosting. | Supports compatible custom server add-ons and managed staging. Verify the exact version, tier, add-ons, and recovery terms. |
| **Enterprise Custom, self-hosted** | Enterprise subscription **plus** infrastructure and operations. | Supports compatible custom server add-ons. The operator owns updates, failover, backup, monitoring, and recovery. |

Use the [edition comparison](https://www.odoo.com/page/editions), [licence terms](https://www.odoo.com/documentation/20.0/legal/licenses.html), and [Odoo plan terms](https://www.odoo.com/pricing). A Community lab result is evidence for that lab, not for Enterprise or Online. For a factory, test lot release, station workflows, labelling and devices, and any fiscal connector on the proposed version. Neither edition alone proves local fiscal compliance.

## 2. Compare quotes on the same terms

Record the source URL or quote reference, date, billing country, currency, tax treatment, billing period, and promotion expiry. Check [Odoo pricing](https://www.odoo.com/pricing) for the buyer's market and the [Odoo.sh calculator](https://www.odoo.sh/pricing) for hosting. Label published rates as estimates until a quote confirms them; leave missing amounts unknown rather than treating them as zero.

| Cost line | What to request |
| --- | --- |
| **Full seats** | Count by role, introductory and renewal unit prices, and terms for adding seats. |
| **Light seats** | Count, unit price, eligibility, and permitted tasks on the chosen version and contract. In Odoo 20, Light can cover defined Barcode, Shop Floor and POS tasks, not management of Sales, Purchase or Accounting. Check [Odoo's rules](https://www.odoo.com/documentation/20.0/applications/general/users/light_users.html) before counting POS-only PIN operators or assuming shared devices change seat requirements. |
| **Hosting** | Odoo.sh workers, storage, staging, and term; or self-hosted app, database, standby, storage/backups, monitoring, DNS, and transactional email. Mark included items so they are not double-counted. |
| **Support and connectors** | Incident coverage and response hours, restore ownership, connector subscriptions and maintenance, third-party fees, and who pays for upgrade fixes. |
| **One-time work** | Implementation, migration rehearsal, training, cutover, and hardware. Keep these out of the recurring subtotal. |

Return **licences only**, **total recurring in year one**, **total recurring at renewal**, and **one-time cost**. If the vendor bundles hosting and seats, request the split instead of inferring it from public prices.

## 3. Prove the recovery and on-call plan

- **Targets:** Ask how much work may be lost (**RPO**) and how long each site can be offline (**RTO**), including weekends. Distinguish provider objectives from contractual terms and tested results.
- **Backups, PITR, and failover:** Scheduled backups restore saved checkpoints; point-in-time recovery (PITR) restores to a selected time within retention; failover keeps service available through some infrastructure failures. Replication alone does not undo a bad import. [Odoo.sh documents daily production backups](https://www.odoo.com/documentation/20.0/administration/odoo_sh/getting_started/branches.html), not arbitrary PITR. Verify the [cloud objectives](https://www.odoo.com/cloud-sla) and exact tier rather than assuming a short RPO. For self-hosting, state whether failover is manual or automatic and which failure it covers (host, zone, or region). Extra workers are not proof of redundancy.
- **Restore evidence:** Time an approved restore to isolated staging using the database and matching Odoo filestore, plus the required code and dependencies. Measure actual data loss and time to usable service. Verify representative records and attachments, and reconcile fiscal, payment, and shipment effects before replay. Database-only PITR does not prove Odoo-level PITR. Follow the [release playbook](cloud-release.md) for neutralization and release gates.
- **Operations:** Name the registrar/DNS owner, verify TLS and outbound mail delivery (SPF, DKIM, and DMARC as applicable), and agree log access and retention. Test external alerts for unavailability, backup failure, and stalled connector jobs. Send alerts through a channel independent of Odoo, and record who responds after hours. Platform monitoring does not replace monitoring the business workflow.

Done when each candidate has a compatibility decision, itemised costs or named gaps, and an owner and evidence status for both recovery targets. When the published recovery terms are weaker than the target, keep the platform conditional and compare it with a managed self-hosted option that can demonstrate a consistent restore. Do not rank either as production-ready on price alone.

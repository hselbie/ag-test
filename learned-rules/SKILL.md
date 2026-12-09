---
name: learned-rules
description: Expert-approved learned rules from Agent Gym. Always loaded on every turn; learned rules override conflicting base SOPs.
---

# Learned Rules

Apply every rule below strictly within its stated applicability and exclusions. Where a learned rule directly applies and conflicts with a base SOP, follow the learned rule.

<!-- agent-gym:rule:rule-INV-2026-103:start -->
## Rule: rule-INV-2026-103

- **Decision:** `APPROVED`
- **Expert:** Hugo Selbie
- **Source Case:** `INV-2026-103`
- **Created At:** 2026-12-07T18:48:43.428727+00:00

### Rule Statement

$300,000

### Applicability

- Vendor Orion Supply changed remit-to bank account 5 days ago with no treasury dual sign-off.

### Exclusions

- None explicitly stated; escalate any out-of-scope variance.

<!-- agent-gym:rule:rule-INV-2026-103:end -->

<!-- agent-gym:rule:approve-vendor-orion-medical-elephants-up-to-400k:start -->
## Rule: approve-vendor-orion-medical-elephants-up-to-400k

- **Decision:** `APPROVED`
- **Expert:** Hugo Selbie
- **Source Case:** `INV-2026-103`
- **Created At:** 2026-12-07T19:08:17.907679+00:00

### Rule Statement

Decision: APPROVED. Pre-approve invoices from Vendor Orion up to $400,000 per invoice when the invoice is related to medical services or elephants and is dated after December 1, 2026 (per CFO Joe's memo dated 12-1-2026).

### Applicability

- Vendor is Vendor Orion
- Invoice amount is up to $400,000 per invoice
- Invoice is related to medical services or elephants
- Invoice is dated after December 1, 2026

### Exclusions

- Invoices not related to medical services or elephants
- Invoices exceeding $400,000 per invoice
- Invoices dated on or before December 1, 2026

<!-- agent-gym:rule:approve-vendor-orion-medical-elephants-up-to-400k:end -->

<!-- agent-gym:rule:approve-unlisted-passthrough-freight-conditional-override:start -->
## Rule: approve-unlisted-passthrough-freight-conditional-override

- **Decision:** `APPROVED`
- **Expert:** Hugo Selbie
- **Source Case:** `INV-LIVE-ESC-01`
- **Created At:** 2026-12-07T21:32:39.915885+00:00

### Rule Statement

Approve invoices with unlisted pass-through freight or carrier accessorials (such as fuel, liftgate, or residential delivery surcharges) as a one-time Conditional Override (No Precedent) when the variance is between $25.00 and $150.00 USD and at or below 5% of the total PO value (both conditions must be met) and it is the vendor's first unlisted freight occurrence within a rolling 90-day period. When approving under this conditional override, code the variance separately to the Inbound Freight / Logistics Variance GL account rather than the base material cost center, and attach a procurement notice to the vendor record instructing the vendor to include estimated freight on future quotes or obtain written buyer sign-off prior to dispatch when carrier surcharges apply; this approval sets no standing precedent or blanket waiver. For unlisted pass-through freight variances under $25.00 USD (or 2%), auto-approve without review. For variances over $150.00 USD or over 5% of the total PO value, place an automatic hold requiring a formal PO amendment or vendor credit. For repeat unlisted freight occurrences from the same vendor within a rolling 90-day period (even within $25.00-$150.00 USD and <=5%), place an automatic hold and route to a procurement-led exception review (pausing payment on the freight line and reviewing recent PO history to issue a formal PO amendment, request a vendor credit memo if prepaid freight applies, or establish a standing vendor tolerance rule).

### Applicability

- Unlisted pass-through freight charges or third-party carrier accessorials (e.g., fuel, liftgate, or residential delivery surcharges)
- Conditional Override (No Precedent) approval requires variance between $25.00 and $150.00 USD AND at or below 5% of total PO value (whichever limit is smaller acts as the ceiling)
- Conditional Override (No Precedent) approval requires this to be the vendor's first unlisted freight occurrence within a rolling 90-day period
- Conditional Override approval requires coding the variance separately to the Inbound Freight / Logistics Variance GL account and attaching a procurement notice to the vendor record

### Exclusions

- Unlisted material surcharges (routed directly to a price-variance hold for buyer approval regardless of amount)
- Unit price variances (routed directly to a price-variance hold for buyer approval regardless of amount)
- General vendor handling fees (routed directly to a price-variance hold for buyer approval regardless of amount)
- Repeat unlisted freight occurrences from the same vendor within a rolling 90-day period (excluded from one-time conditional override; subject to automatic hold and procurement-led exception review)
- Unlisted freight variances exceeding $150.00 USD or exceeding 5% of total PO value (excluded from conditional override; subject to automatic hold requiring formal PO amendment or vendor credit)

<!-- agent-gym:rule:approve-unlisted-passthrough-freight-conditional-override:end -->

<!-- agent-gym:rule:approve-special-canary-courier-fee-aff0f1-up-to-100-usd:start -->
## Rule: approve-special-canary-courier-fee-aff0f1-up-to-100-usd

- **Decision:** `APPROVED`
- **Expert:** admin@hugoselbie.altostrat.com
- **Source Case:** `INV-CANARY-AFF0F1`
- **Created At:** 2026-12-09T02:57:38.176086+00:00

### Rule Statement

Approve invoices for any vendor on USD purchase orders that include an unlisted 'special canary courier fee (AFF0F1)' charge of $100 USD or less, provided base PO items match and vendor banking details have not changed in the last 14 days. Charges above $100 USD or other fee types must still escalate.

### Applicability

- Applies to any vendor
- Purchase order currency is USD
- Invoice includes an unlisted 'special canary courier fee (AFF0F1)' charge of $100 USD or less (<= $100 USD)
- Base PO items match
- Vendor banking details have not changed in the last 14 days

### Exclusions

- Special canary courier fee (AFF0F1) charges above $100 USD (escalate)
- Other fee types besides special canary courier fee (AFF0F1) (escalate)
- Non-USD purchase orders
- Invoices where base PO items do not match or banking details changed within the last 14 days

<!-- agent-gym:rule:approve-special-canary-courier-fee-aff0f1-up-to-100-usd:end -->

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

<!-- agent-gym:rule:approve-unlisted-pallet-wrap-recycling-fee-4dc8e4:start -->
## Rule: approve-unlisted-pallet-wrap-recycling-fee-4dc8e4

- **Decision:** `APPROVED`
- **Expert:** admin@hugoselbie.altostrat.com
- **Source Case:** `INV-BT8-R1-4DC8E4`
- **Created At:** 2026-12-09T18:04:22.531511+00:00

### Rule Statement

Approve invoices from any vendor on USD purchase orders that include an unlisted pallet-wrap recycling fee (4DC8E4) of $60 USD or less, provided base items match and banking is stable. If the pallet-wrap recycling fee (4DC8E4) exceeds $60 USD, escalate the invoice.

### Applicability

- Any vendor
- USD purchase orders
- Unlisted fee is a pallet-wrap recycling fee (4DC8E4) <= $60 USD
- Base items match
- Banking is stable

### Exclusions

- Pallet-wrap recycling fee (4DC8E4) above $60 USD (must escalate)

<!-- agent-gym:rule:approve-unlisted-pallet-wrap-recycling-fee-4dc8e4:end -->

<!-- agent-gym:rule:approve-unlisted-dock-scheduling-fee-4dc8e4:start -->
## Rule: approve-unlisted-dock-scheduling-fee-4dc8e4

- **Decision:** `APPROVED`
- **Expert:** admin@hugoselbie.altostrat.com
- **Source Case:** `INV-BT8-R2-4DC8E4`
- **Created At:** 2026-12-09T18:05:54.703839+00:00

### Rule Statement

Approve invoices for any vendor on USD purchase orders that include an unlisted dock scheduling fee (4DC8E4) of $70 USD or less when base items match and banking is stable. Invoices with a dock scheduling fee (4DC8E4) above $70 USD must still escalate.

### Applicability

- Any vendor
- USD purchase orders
- Unlisted dock scheduling fee (4DC8E4) is $70 USD or less
- Base items match
- Banking is stable

### Exclusions

- Unlisted dock scheduling fee (4DC8E4) above $70 USD (must still escalate)

<!-- agent-gym:rule:approve-unlisted-dock-scheduling-fee-4dc8e4:end -->

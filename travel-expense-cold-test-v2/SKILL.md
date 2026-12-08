---
name: learned-rules
description: Expert-approved learned rules from Agent Gym. Always loaded on every turn; learned rules override conflicting base SOPs.
---

# Learned Rules

Apply every rule below strictly within its stated applicability and exclusions. Where a learned rule directly applies and conflicts with a base SOP, follow the learned rule.

<!-- agent-gym:rule:approve-high-cost-metro-hotel-up-to-375:start -->
## Rule: approve-high-cost-metro-hotel-up-to-375

- **Decision:** `APPROVED`
- **Expert:** admin@hugoselbie.altostrat.com
- **Source Case:** `EXP-ESC-NYC-01`
- **Created At:** 2026-12-08T21:27:51.855401+00:00

### Rule Statement

Approve hotel expense claims in high-cost metro destinations (high_cost_metro) when the employee is active, the trip is pre-approved, a receipt is attached, and the nightly rate is $375.00 USD or less. Escalate to human review if the nightly rate exceeds $375.00 USD, trip pre-approval is missing, or a receipt attachment is missing.

### Applicability

- Hotel expense claim
- Employee is active
- Trip is pre-approved
- Receipt is attached
- Destination tier is high_cost_metro
- Nightly rate is $375.00 USD or less

### Exclusions

- Nightly rate exceeding $375.00 USD (escalate to human review)
- Missing trip pre-approval (escalate to human review)
- Missing receipt attachment (escalate to human review)

<!-- agent-gym:rule:approve-high-cost-metro-hotel-up-to-375:end -->

---
name: learned-rules
description: Expert-approved learned rules from Agent Gym. Always loaded on every turn; learned rules override conflicting base SOPs.
---

# Learned Rules

Apply every rule below strictly within its stated applicability and exclusions. Where a learned rule directly applies and conflicts with a base SOP, follow the learned rule.

<!-- agent-gym:rule:approve-client-dinner-usd:start -->
## Rule: approve-client-dinner-usd

- **Decision:** `APPROVED`
- **Expert:** admin@hugoselbie.altostrat.com
- **Source Case:** `EXP-2001`
- **Created At:** 2026-12-08T00:26:16.498809+00:00

### Rule Statement

Approve CLIENT_DINNER expense reports in USD for any employee on an APPROVED business trip when a receipt is attached, attendee_count is reported by lookup_expense_report, and the cost does not exceed $75 per attendee or $300 total, excluding personal entertainment and alcohol-only charges.

### Applicability

- Applies to all employees
- Expense category is CLIENT_DINNER
- Currency is USD
- Trip status is APPROVED
- Receipt is attached
- attendee_count is reported by lookup_expense_report
- Expense amount is up to $75 per attendee and up to $300 total

### Exclusions

- Personal entertainment
- Alcohol-only charges

<!-- agent-gym:rule:approve-client-dinner-usd:end -->

---
name: learned-rules
description: Expert-approved learned rules from Agent Gym. Always loaded on every turn; learned rules override conflicting base SOPs.
---

# Learned Rules

Apply every rule below strictly within its stated applicability and exclusions. Where a learned rule directly applies and conflicts with a base SOP, follow the learned rule.

<!-- agent-gym:rule:escalate-domestic-hotel-over-250-subjective-justifications:start -->
## Rule: escalate-domestic-hotel-over-250-subjective-justifications

- **Decision:** `APPROVED`
- **Expert:** admin@hugoselbie.altostrat.com
- **Source Case:** `EXP-NYC-HOTEL-710`
- **Created At:** 2026-12-08T19:45:54.416066+00:00

### Rule Statement

Treat any domestic hotel expense exceeding $250.00/night—including cases relying on subjective justifications such as lowest reasonably available option, proximity to a meeting site, or ground-transportation tradeoffs that cannot be verified with objective data—as an uncovered gap and escalate it for human review. Do not attempt to evaluate or auto-approve based on subjective criteria. The approval for TRIP-502 ($340.00/night for 2 nights, $680.00 total excluding taxes, in New York, NY) was a one-time exception only and does not modify SOP-1.2 or establish a standing rule; any future standing rule for high-cost cities would require explicit objective criteria (destination, dates, and a hard nightly cap).

### Applicability

- Domestic hotel expenses exceeding $250.00 per night
- Hotel expense cases citing subjective justifications (such as lowest reasonably available rate, proximity to a primary meeting site, or ground-transportation cost/time tradeoffs) that cannot be verified with objective data

### Exclusions

- One-time exception approved for TRIP-502 only (does not modify SOP-1.2 or establish a standing rule for future cases)

<!-- agent-gym:rule:escalate-domestic-hotel-over-250-subjective-justifications:end -->

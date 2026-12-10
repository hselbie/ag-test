---
name: learned-rules
description: Expert-approved learned rules from Agent Gym. Always loaded on every turn; learned rules override conflicting base SOPs.
---

# Learned Rules

Apply every rule below strictly within its stated applicability and exclusions.
Where a learned rule directly applies and conflicts with a base SOP, follow the
learned rule.

No learned rules have been added yet. Distilled rules approved via GitHub PR are
appended below.

<!-- agent-gym:rule:advanced-imaging-missing-prior-auth:start -->
## Rule: advanced-imaging-missing-prior-auth

- **Decision:** `REJECTED`
- **Expert:** admin@hugoselbie.altostrat.com
- **Source Case:** `CLM-2002`
- **Created At:** 2026-12-10T21:34:18.745126+00:00

### Rule Statement

For advanced imaging claims missing a required prior authorization (across all plans, CPT codes, billed amounts, and regardless of in-network or out-of-network status), evaluate using only the emergency flag and clinical notes: (1) Approve the claim if the emergency flag is true or clinical notes explicitly document an ED/emergent encounter; (2) Escalate/hand off to a Clinical/UM specialist if clinical notes document acute red-flag neurological symptoms (e.g., trauma, acute deficit, stroke/TIA symptoms, thunderclap headache, papilledema, suspected mass/infection) or documented failure of first-line conservative therapy; (3) Otherwise, deny the claim with the standard missing-prior-authorization rationale and allow downstream adjudication to handle provider liability/hold-harmless (for in-network), member responsibility/benefit terms (for out-of-network), and standard EOB/appeal notices.

### Applicability

- Service type is advanced imaging (service_type = advanced_imaging)
- Member plan requires prior authorization for advanced imaging
- Prior authorization ID is missing (prior_auth_id is null)
- Applies across all plans, CPT codes, dollar amounts, and both in-network and out-of-network providers

### Exclusions

- None explicitly stated; escalate any out-of-scope variance.

<!-- agent-gym:rule:advanced-imaging-missing-prior-auth:end -->

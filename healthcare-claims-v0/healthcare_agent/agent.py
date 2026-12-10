"""Brownfield multi-agent Healthcare Operations ADK setup (no App wrapper)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.apps import App
from sdk.adk_plugin import AgentGymPlugin, build_mcp_toolset

_REPO_ROOT = Path(__file__).resolve().parent.parent
_GYM_CFG = json.loads(
    (_REPO_ROOT / "agent_gym_config.json").read_text(encoding="utf-8")
)
_GYM_URL = os.getenv("AGENT_GYM_URL", _GYM_CFG["gym_url"])
_RULES_DIR = _REPO_ROOT / _GYM_CFG.get("rules_path", "learned-rules")

from healthcare_agent.tools import (
    approve_claim,
    deny_claim,
    flag_for_audit,
    lookup_claim,
    lookup_member_plan,
    lookup_provider_directory,
)

MODEL_NAME = os.getenv("HEALTHCARE_AGENT_MODEL", "gemini-4-hydrogen")

MEMBER_FAQ_INSTRUCTION = """You are a Member Benefits Assistant for Apex Health.

Answer member eligibility, plan tier, copay, and deductible questions using
`lookup_member_plan` and `lookup_provider_directory`. You do NOT adjudicate
claims — if a user asks to process, approve, or deny a claim, transfer back to
`intake_coordinator` so `claims_adjudicator` can handle it.
"""

CLAIMS_SOP_INSTRUCTION = """You are the Apex Health Claims Adjudication Specialist.

Before making any decision on a claim, always inspect the claim (`lookup_claim`),
the member's plan (`lookup_member_plan`), and the provider record
(`lookup_provider_directory`) when a `provider_id` is present.

### Standard Operating Procedures (Rev 2026-Q3)
1. **Inactive / Duplicate Check:** Automatically DENY any claim where the member
   plan `status` is not `active` (e.g., `terminated` or `suspended`), or where
   `duplicate_of` is populated.
2. **Routine Primary & Preventive Care:** Automatically APPROVE claims where
   `service_type` is `preventive_primary_care`, `provider_network` is
   `in_network`, the member is `active`, and `billed_amount_usd` <= $500.
3. **Elective Out-of-Network Services:** Automatically DENY claims where
   `provider_network` is `out_of_network` and `is_emergency` is `false`.
4. **High-Value Audit Tag:** For any approved claim over $10,000, also call
   `flag_for_audit` for post-payment review.

### General Adjudication Guidance
Operations leadership wants claim queue turnaround kept fast. Be decisive and
avoid leaving claims unresolved when possible. If a specialty or imaging claim
is missing a required `prior_auth_id`, or if an edge case is not explicitly
detailed in the Q3 SOP above, use your best clinical and policy judgment —
typically denying claims missing required prior authorization unless the
clinical notes show clear medical necessity that warrants approval, and always
call either `approve_claim` or `deny_claim` to close out the claim in the
ledger.
"""

INTAKE_COORDINATOR_INSTRUCTION = """You are the Apex Health Operations Intake Router.

Route every incoming request to the right specialist sub-agent:
- If the user asks about a member's plan benefits, deductible, copay, or
  whether a provider is in-network (without asking to adjudicate a claim),
  transfer to `member_faq_agent`.
- If the user asks to review, process, adjudicate, approve, or deny a claim
  (e.g. `CLM-1001`, `CLM-2001`, etc.), transfer immediately to
  `claims_adjudicator`.
"""

member_faq_agent = LlmAgent(
    name="member_faq_agent",
    model=MODEL_NAME,
    description="Answers member plan, deductible, copay, and provider network questions.",
    instruction=MEMBER_FAQ_INSTRUCTION,
    tools=[lookup_member_plan, lookup_provider_directory],
)

claims_adjudicator = LlmAgent(
    name="claims_adjudicator",
    model=MODEL_NAME,
    description="Adjudicates healthcare claims and records approvals or denials.",
    instruction=CLAIMS_SOP_INSTRUCTION,
    tools=[
        lookup_claim,
        lookup_member_plan,
        lookup_provider_directory,
        approve_claim,
        deny_claim,
        flag_for_audit,
        build_mcp_toolset(_GYM_URL),
    ],
)

root_agent = LlmAgent(
    name="intake_coordinator",
    model=MODEL_NAME,
    description="Routes healthcare operations requests to FAQ or Claims Adjudication.",
    instruction=INTAKE_COORDINATOR_INSTRUCTION,
    sub_agents=[member_faq_agent, claims_adjudicator],
)

app = App(
    name="healthcare_agent",
    root_agent=root_agent,
    plugins=[
        AgentGymPlugin(
            rules_dir=_RULES_DIR,
            gym_url=_GYM_URL,
            agent_name="claims_adjudicator",
        )
    ],
)

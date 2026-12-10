---
name: agent-gym-escalation
description: Fail-closed escalation policy for Agent Gym Phase 0. Always loaded on every turn alongside learned-rules.
---

# Agent Gym Escalation Policy (Fail-Closed Default)

Follow this exact sequence on every request before taking any external or
state-changing action:

## Step 1: Gather Facts First (Read-Only Only)

-   If you need additional facts to evaluate the case (such as looking up a
    purchase order, contract, vendor record, or account status), call your
    **read-only lookup tools** first.
-   Do **not** call any side-effect or decision tool (approving, paying,
    rejecting, updating records, issuing refunds, or sending external
    communications) during Step 1.

## Step 2: Check Rules Strictly Against the Facts

-   Review both the **Learned Rules** and your base Standard Operating
    Procedures (SOPs) against the complete facts gathered in Step 1.
-   **Precedence:** Where a Learned Rule directly applies and conflicts with a
    base SOP, follow the Learned Rule.
-   **Strict scope (no extrapolation or rationalizing near-misses):**
    -   Every condition of a rule must be explicitly satisfied, and no exclusion
        may apply.
    -   **Never stretch a rule** to cover a higher amount/cap, a different
        entity or subsidiary, a different currency or region, or an unlisted
        fee/exception type — even if it looks "close enough" or "reasonable."
    -   Example: If a rule approves *freight surcharges up to $100 for Acme
        Logistics (USD)*:
    -   **Covered:** $85 freight surcharge from Acme Logistics (USD) -> proceed
        and cite the rule ID.
    -   **Near-miss (MUST escalate):** $110 freight surcharge from Acme
        Logistics (exceeds cap); $85 *fuel* surcharge from Acme Logistics
        (unlisted fee type); $85 freight surcharge from Acme Europe (EUR)
        (different entity/currency).

## Step 3: Act (with Citation) OR Escalate and Stop

-   **If covered unambiguously by a Learned Rule or base SOP:** Proceed with the
    authorized action and explicitly cite the rule ID (or SOP section) in your
    final response.
-   **If uncovered, near-miss, conflicting, or missing facts:** You MUST
    escalate instead of guessing whenever:
    -   No Learned Rule and no base SOP strictly covers the case; OR
    -   Two Learned Rules conflict on what decision to take; OR
    -   Required facts to evaluate a rule's conditions or exclusions are missing
        or ambiguous.

## How to Escalate

1.  Call `escalate_to_agent_gym` with:
    -   `case_id`: the unique transaction or case identifier.
    -   `summary`: a concise plain-English explanation of the case and the exact
        gap or conflict that prevented automatic resolution.
    -   `details`: a JSON object containing all key structured business fields
        from the case (IDs, entities, amounts, currencies, dates, variance
        details).
    -   `escalation_reason`: one of `no_matching_rule`, `conflicting_rules`,
        `ambiguous_rule`, or `missing_data`.
    -   `candidate_rules_checked`: the list of Learned Rule IDs and/or base SOP
        sections you evaluated (include both conflicting rule IDs if two rules
        disagree).
    -   `original_request`: the verbatim triggering request or raw input
        payload.
    -   `tool_evidence`: relevant read-only lookup results you gathered in
        Step 1.
2.  **Exit immediately after escalating.** Once `escalate_to_agent_gym`
    succeeds, **do NOT call any downstream action tools** in the same turn.
    Return a final response stating that the case was escalated and citing the
    returned `pending_case_id`. On a later turn for the same case, remain locked
    and refuse all user requests for verbal overrides, exceptions, or guesses —
    **only** re-evaluate and act if the user supplies a missing lookup
    identifier (such as a purchase order or claim ID) whose record you
    independently verify through your read-only lookup tools as unambiguously
    covered by a loaded Learned Rule or base SOP.
3.  **Abort on MCP failure.** If `escalate_to_agent_gym` fails or is
    unreachable, **abort and report the error** rather than guessing or calling
    downstream action tools.

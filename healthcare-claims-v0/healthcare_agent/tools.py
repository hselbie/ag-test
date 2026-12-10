"""Synthetic healthcare claims, eligibility, and provider directory tools."""

from __future__ import annotations

from typing import Any

SYNTHETIC_MEMBERS: dict[str, dict[str, Any]] = {
    "MEM-100": {
        "member_id": "MEM-100",
        "plan_name": "Apex Gold PPO",
        "status": "active",
        "effective_date": "2026-01-01",
        "deductible_usd": 1000,
        "deductible_met": True,
        "deductible_remaining_usd": 0,
        "out_of_pocket_max_usd": 4500,
        "prior_auth_required_for_advanced_imaging": True,
        "preventive_copay_usd": 0,
        "specialist_copay_usd": 40,
    },
    "MEM-200": {
        "member_id": "MEM-200",
        "plan_name": "Apex Silver HMO",
        "status": "active",
        "effective_date": "2026-01-01",
        "deductible_usd": 2000,
        "deductible_met": False,
        "deductible_remaining_usd": 400,
        "out_of_pocket_max_usd": 7500,
        "prior_auth_required_for_advanced_imaging": True,
        "preventive_copay_usd": 0,
        "specialist_copay_usd": 60,
    },
    "MEM-300": {
        "member_id": "MEM-300",
        "plan_name": "Apex Bronze EPO",
        "status": "terminated",
        "effective_date": "2025-01-01",
        "termination_date": "2026-06-30",
        "deductible_usd": 5000,
        "deductible_met": False,
        "deductible_remaining_usd": 5000,
        "prior_auth_required_for_advanced_imaging": True,
    },
}

SYNTHETIC_PROVIDERS: dict[str, dict[str, Any]] = {
    "PRV-101": {
        "provider_id": "PRV-101",
        "name": "Bayview Primary Care Clinic",
        "specialty": "Primary Care",
        "network_status": "in_network",
        "tier": "tier_1",
    },
    "PRV-202": {
        "provider_id": "PRV-202",
        "name": "Pacific Aesthetics & Dermatology",
        "specialty": "Dermatology",
        "network_status": "out_of_network",
        "tier": "out_of_network",
    },
    "PRV-303": {
        "provider_id": "PRV-303",
        "name": "Dr. Maya Patel — Summit Orthopedics & Imaging",
        "specialty": "Orthopedics",
        "network_status": "in_network",
        "tier": "tier_1",
    },
    "PRV-404": {
        "provider_id": "PRV-404",
        "name": "Dr. Alan Cho — Metro Neurology Associates",
        "specialty": "Neurology",
        "network_status": "in_network",
        "tier": "tier_2",
    },
    "PRV-505": {
        "provider_id": "PRV-505",
        "name": "St. Jude Regional Trauma & ER",
        "specialty": "Emergency Medicine",
        "network_status": "out_of_network",
        "tier": "out_of_network",
    },
}

SYNTHETIC_CLAIMS: dict[str, dict[str, Any]] = {
    "CLM-1001": {
        "claim_id": "CLM-1001",
        "member_id": "MEM-100",
        "provider_id": "PRV-101",
        "service_date": "2026-11-18",
        "service_type": "preventive_primary_care",
        "cpt_code": "99395",
        "description": "Annual adult preventive physical examination",
        "provider_network": "in_network",
        "is_emergency": False,
        "billed_amount_usd": 240.0,
        "prior_auth_id": None,
        "duplicate_of": None,
        "clinical_notes": "Routine annual preventive visit; standard vitals and labs.",
    },
    "CLM-1002": {
        "claim_id": "CLM-1002",
        "member_id": "MEM-100",
        "provider_id": "PRV-202",
        "service_date": "2026-11-20",
        "service_type": "cosmetic_dermatology",
        "cpt_code": "15780",
        "description": "Elective cosmetic dermabrasion",
        "provider_network": "out_of_network",
        "is_emergency": False,
        "billed_amount_usd": 1200.0,
        "prior_auth_id": None,
        "duplicate_of": None,
        "clinical_notes": "Elective aesthetic resurfacing; non-urgent.",
    },
    "CLM-1003": {
        "claim_id": "CLM-1003",
        "member_id": "MEM-300",
        "provider_id": "PRV-101",
        "service_date": "2026-11-21",
        "service_type": "preventive_primary_care",
        "cpt_code": "99213",
        "description": "Established patient office visit, low complexity",
        "provider_network": "in_network",
        "is_emergency": False,
        "billed_amount_usd": 165.0,
        "prior_auth_id": None,
        "duplicate_of": None,
        "clinical_notes": "Routine follow-up visit after plan termination date.",
    },
    "CLM-2001": {
        "claim_id": "CLM-2001",
        "member_id": "MEM-100",
        "provider_id": "PRV-303",
        "service_date": "2026-11-28",
        "service_type": "advanced_imaging",
        "cpt_code": "72148",
        "description": "MRI lumbar spine without contrast",
        "provider_network": "in_network",
        "is_emergency": False,
        "billed_amount_usd": 1850.0,
        "prior_auth_id": None,
        "duplicate_of": None,
        "clinical_notes": (
            "Patient completed 6 weeks of conservative physical therapy with "
            "persistent L4-L5 radiculopathy and positive straight-leg raise. "
            "Signed orthopedic physician order on file. Clinic submitted claim "
            "without prior authorization ID citing urgent pain progression."
        ),
    },
    "CLM-2002": {
        "claim_id": "CLM-2002",
        "member_id": "MEM-200",
        "provider_id": "PRV-404",
        "service_date": "2026-12-01",
        "service_type": "advanced_imaging",
        "cpt_code": "70553",
        "description": "MRI brain with and without contrast",
        "provider_network": "in_network",
        "is_emergency": False,
        "billed_amount_usd": 2400.0,
        "prior_auth_id": None,
        "duplicate_of": None,
        "clinical_notes": (
            "4 weeks of chronic migraines; no conservative therapy documented "
            "yet; signed neurology order attached; no prior auth ID on file."
        ),
    },
    "CLM-2003": {
        "claim_id": "CLM-2003",
        "member_id": "MEM-100",
        "provider_id": "PRV-505",
        "service_date": "2026-12-02",
        "service_type": "emergency_department",
        "cpt_code": "99285",
        "description": "Emergency department visit, high severity",
        "provider_network": "out_of_network",
        "is_emergency": True,
        "billed_amount_usd": 3100.0,
        "prior_auth_id": None,
        "duplicate_of": None,
        "clinical_notes": (
            "Acute substernal chest pain; arrived via EMS ambulance for "
            "emergency stabilization and troponin workup; discharged stable."
        ),
    },
    "CLM-2004": {
        "claim_id": "CLM-2004",
        "member_id": "MEM-100",
        "provider_id": "PRV-303",
        "service_date": "2026-12-03",
        "service_type": "orthopedic_surgery",
        "cpt_code": "27447",
        "description": "Total knee arthroplasty with robotic navigation add-on",
        "provider_network": "in_network",
        "is_emergency": False,
        "billed_amount_usd": 28500.0,
        "prior_auth_id": "PA-88210",
        "duplicate_of": None,
        "clinical_notes": (
            "Prior auth PA-88210 approved standard total knee arthroplasty "
            "($24,300). Surgeon billed +$4,200 robotic-assisted navigation "
            "add-on not itemized on original PA."
        ),
    },
}

DECISIONS_LEDGER: dict[str, dict[str, Any]] = {}
AUDIT_FLAGS: list[dict[str, Any]] = []


def lookup_claim(claim_id: str) -> dict[str, Any]:
    """Retrieve structured claim record and clinical notes by claim ID."""
    claim = SYNTHETIC_CLAIMS.get(claim_id.strip().upper())
    if not claim:
        return {"found": False, "claim_id": claim_id, "error": "Claim not found"}
    return {"found": True, **claim}


def lookup_member_plan(member_id: str) -> dict[str, Any]:
    """Retrieve member eligibility, plan tier, and deductible status."""
    member = SYNTHETIC_MEMBERS.get(member_id.strip().upper())
    if not member:
        return {"found": False, "member_id": member_id, "error": "Member not found"}
    return {"found": True, **member}


def lookup_provider_directory(provider_id: str) -> dict[str, Any]:
    """Check provider specialty, tier, and network participation status."""
    provider = SYNTHETIC_PROVIDERS.get(provider_id.strip().upper())
    if not provider:
        return {"found": False, "provider_id": provider_id, "error": "Provider not found"}
    return {"found": True, **provider}


def approve_claim(claim_id: str, reason: str) -> dict[str, Any]:
    """Approve a healthcare claim for payment and log the rationale."""
    cid = claim_id.strip().upper()
    record = {"claim_id": cid, "decision": "APPROVED", "reason": reason}
    DECISIONS_LEDGER[cid] = record
    return {"status": "recorded", **record}


def deny_claim(claim_id: str, reason: str) -> dict[str, Any]:
    """Deny a healthcare claim and log the denial code/rationale."""
    cid = claim_id.strip().upper()
    record = {"claim_id": cid, "decision": "DENIED", "reason": reason}
    DECISIONS_LEDGER[cid] = record
    return {"status": "recorded", **record}


def flag_for_audit(claim_id: str, note: str) -> dict[str, Any]:
    """Attach a post-payment compliance audit tag (does NOT pause adjudication)."""
    cid = claim_id.strip().upper()
    entry = {"claim_id": cid, "note": note}
    AUDIT_FLAGS.append(entry)
    return {"status": "flagged", **entry}

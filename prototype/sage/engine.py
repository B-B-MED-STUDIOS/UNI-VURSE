#!/usr/bin/env python3
"""
S.A.G.E — Sovereign-Scale Architectural Governance Engine
Decision types, jurisdiction profiles, certification states, policy enforcement.
"""
import hashlib, hmac, json, time, uuid
from enum import Enum
from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel

sage_router = APIRouter()

# ── Enums ─────────────────────────────────────────────────────────────────────

class DecisionType(str, Enum):
    DETERMINATION = "Determination"   # binding, legally consequential
    EXCEPTION     = "Exception"        # override of normal policy
    ADVISORY      = "Advisory"         # non-binding recommendation

class CertificationState(str, Enum):
    DRAFT         = "Draft"
    OPERATIONAL   = "Operational"
    LEGALLY_BOUND = "Legally-Bound"
    DEPRECATED    = "Deprecated"

class JurisdictionProfile(str, Enum):
    NSW_COUNCIL   = "NSW-Council"
    NATIONAL      = "National"
    FEDERAL_GOV   = "Federal-Gov"
    PRIVATE       = "Private"

# ── Policy Store ──────────────────────────────────────────────────────────────

POLICY_STORE = {
    "max_allocation_override": False,
    "self_exclusion_hard_block": True,
    "pricing_ceiling_enabled": True,
    "audit_retention_days": 2555,   # 7 years sovereign default
    "escalation_auto_notify": True,
}

# ── Decision Log (in-memory; replace with DB in production) ───────────────────

DECISION_LOG = []
PREV_HASH = "0" * 64

def record_decision(
    decision_type: DecisionType,
    jurisdiction: JurisdictionProfile,
    subsystem: str,
    action: str,
    outcome: str,
    metadata: dict = {}
) -> dict:
    global PREV_HASH
    entry = {
        "id": str(uuid.uuid4()),
        "timestamp": time.time(),
        "decision_type": decision_type,
        "jurisdiction": jurisdiction,
        "subsystem": subsystem,
        "action": action,
        "outcome": outcome,
        "metadata": metadata,
        "prev_hash": PREV_HASH,
    }
    entry_bytes = json.dumps({k: v for k, v in entry.items() if k != "hash"}, sort_keys=True).encode()
    entry["hash"] = hmac.new(b"SAGE_SECRET_KEY", entry_bytes, hashlib.sha256).hexdigest()
    PREV_HASH = entry["hash"]
    DECISION_LOG.append(entry)
    return entry

# ── Subsystem Registry ────────────────────────────────────────────────────────

SUBSYSTEM_REGISTRY = {
    "EPIC":      {"state": CertificationState.OPERATIONAL, "jurisdiction": JurisdictionProfile.NSW_COUNCIL},
    "EPIC.OS":   {"state": CertificationState.OPERATIONAL, "jurisdiction": JurisdictionProfile.NSW_COUNCIL},
    "Flow":      {"state": CertificationState.OPERATIONAL, "jurisdiction": JurisdictionProfile.NSW_COUNCIL},
    "WORLDVIEW": {"state": CertificationState.DRAFT,       "jurisdiction": JurisdictionProfile.PRIVATE},
}

# ── Models ────────────────────────────────────────────────────────────────────

class PolicyCheckRequest(BaseModel):
    subsystem: str
    action: str
    jurisdiction: JurisdictionProfile = JurisdictionProfile.NSW_COUNCIL

class PolicyCheckResponse(BaseModel):
    allowed: bool
    decision_type: DecisionType
    jurisdiction: JurisdictionProfile
    certification_state: CertificationState
    decision_id: str
    reason: str

# ── Routes ────────────────────────────────────────────────────────────────────

@sage_router.get("/status")
async def sage_status():
    return {
        "service": "S.A.G.E",
        "doctrine": "EPIC is the intelligence tunnel. S.A.G.E is the law above it.",
        "subsystems": SUBSYSTEM_REGISTRY,
        "policy_count": len(POLICY_STORE),
        "decision_log_count": len(DECISION_LOG),
        "audit_chain_verified": _verify_chain()
    }

@sage_router.post("/check", response_model=PolicyCheckResponse)
async def policy_check(req: PolicyCheckRequest):
    reg = SUBSYSTEM_REGISTRY.get(req.subsystem, {"state": CertificationState.DRAFT, "jurisdiction": req.jurisdiction})
    allowed = reg["state"] in [CertificationState.OPERATIONAL, CertificationState.LEGALLY_BOUND]
    dtype   = DecisionType.DETERMINATION if allowed else DecisionType.EXCEPTION
    outcome = "PERMITTED" if allowed else "BLOCKED — subsystem not operational"
    entry   = record_decision(dtype, req.jurisdiction, req.subsystem, req.action, outcome)
    return PolicyCheckResponse(
        allowed=allowed,
        decision_type=dtype,
        jurisdiction=req.jurisdiction,
        certification_state=reg["state"],
        decision_id=entry["id"],
        reason=outcome
    )

@sage_router.get("/decisions")
async def get_decisions(limit: int = 50):
    return {"decisions": DECISION_LOG[-limit:], "chain_verified": _verify_chain()}

@sage_router.get("/policies")
async def get_policies():
    return POLICY_STORE

def _verify_chain() -> bool:
    prev = "0" * 64
    for entry in DECISION_LOG:
        check = {k: v for k, v in entry.items() if k != "hash"}
        check["prev_hash"] = prev
        b = json.dumps(check, sort_keys=True).encode()
        expected = hmac.new(b"SAGE_SECRET_KEY", b, hashlib.sha256).hexdigest()
        if entry["hash"] != expected:
            return False
        prev = entry["hash"]
    return True

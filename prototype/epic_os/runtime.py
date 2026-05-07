#!/usr/bin/env python3
"""
EPIC.OS — Sovereign Runtime
Mode enforcement, configuration versioning, audit stream.
"""
import hashlib, hmac, json, time, uuid
from enum import Enum
from fastapi import APIRouter
from pydantic import BaseModel

epicos_router = APIRouter()

# ── Mode System ───────────────────────────────────────────────────────────────

class OperatingMode(str, Enum):
    SIMULATION  = "Simulation"
    CONTROLLED  = "Controlled-Live"
    PRODUCTION  = "Production"

SYSTEM_STATE = {
    "mode": OperatingMode.SIMULATION,
    "version": "1.0.0",
    "data_residency": "ap-southeast-2",
    "encryption": "AES-256-GCM",
    "audit_verified": True,
    "started_at": time.time()
}

# ── Audit Chain ───────────────────────────────────────────────────────────────

AUDIT_CHAIN: list = []
_PREV_HASH = "0" * 64

def write_audit(subsystem: str, event: str, payload: dict) -> dict:
    global _PREV_HASH
    entry = {
        "id": str(uuid.uuid4()),
        "timestamp": time.time(),
        "subsystem": subsystem,
        "event": event,
        "payload": payload,
        "prev_hash": _PREV_HASH,
        "mode": SYSTEM_STATE["mode"],
    }
    raw = json.dumps({k: v for k, v in entry.items() if k != "hash"}, sort_keys=True).encode()
    entry["hash"] = hmac.new(b"EPICOS_AUDIT_KEY", raw, hashlib.sha256).hexdigest()
    _PREV_HASH = entry["hash"]
    AUDIT_CHAIN.append(entry)
    return entry

def verify_audit_chain() -> bool:
    prev = "0" * 64
    for entry in AUDIT_CHAIN:
        check = {k: v for k, v in entry.items() if k != "hash"}
        check["prev_hash"] = prev
        raw = json.dumps(check, sort_keys=True).encode()
        expected = hmac.new(b"EPICOS_AUDIT_KEY", raw, hashlib.sha256).hexdigest()
        if entry["hash"] != expected:
            return False
        prev = entry["hash"]
    return True

# ── Models ────────────────────────────────────────────────────────────────────

class ModeChangeRequest(BaseModel):
    new_mode: OperatingMode
    authorised_by: str

# ── Routes ────────────────────────────────────────────────────────────────────

@epicos_router.get("/status")
async def epicos_status():
    SYSTEM_STATE["audit_verified"] = verify_audit_chain()
    return {"service": "EPIC.OS", **SYSTEM_STATE, "audit_entries": len(AUDIT_CHAIN)}

@epicos_router.post("/mode")
async def change_mode(req: ModeChangeRequest):
    old_mode = SYSTEM_STATE["mode"]
    SYSTEM_STATE["mode"] = req.new_mode
    entry = write_audit("EPIC.OS", "mode_change", {"from": old_mode, "to": req.new_mode, "authorised_by": req.authorised_by})
    return {"previous_mode": old_mode, "new_mode": req.new_mode, "audit_id": entry["id"]}

@epicos_router.get("/audit")
async def get_audit(limit: int = 100):
    return {
        "audit": AUDIT_CHAIN[-limit:],
        "chain_verified": verify_audit_chain(),
        "total_entries": len(AUDIT_CHAIN)
    }

@epicos_router.post("/audit/write")
async def manual_audit(subsystem: str, event: str, payload: dict = {}):
    entry = write_audit(subsystem, event, payload)
    return {"audit_id": entry["id"], "hash": entry["hash"]}

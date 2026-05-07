#!/usr/bin/env python3
"""
EPIC — Emergency Pressure Intelligence Core
Event Fusion, Predictive Routing, Resource Allocation engines.
"""
import time, uuid
from typing import List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from flow.graph import FLOW_GRAPH, get_node, get_pressure
from sage.engine import record_decision, DecisionType, JurisdictionProfile, PolicyCheckRequest, policy_check

epic_router = APIRouter()

# ── Event Store ───────────────────────────────────────────────────────────────

EVENTS: List[dict] = []
ALLOCATIONS: List[dict] = []

# ── Models ────────────────────────────────────────────────────────────────────

class Event(BaseModel):
    node_id: str
    event_type: str          # capacity_update | incident | booking | shock
    value: float
    source: str = "system"

class AllocationRequest(BaseModel):
    from_node: str
    to_node: str
    resource_type: str
    quantity: float
    priority: int = 1        # 1=low, 2=med, 3=high, 4=critical

# ── Engine 1: Event Fusion ────────────────────────────────────────────────────

@epic_router.post("/event")
async def ingest_event(event: Event):
    """Ingest a raw event and update node pressure index."""
    node = get_node(event.node_id)
    if not node:
        return {"error": f"Node {event.node_id} not found"}
    # Pressure delta: positive = more pressure
    delta = event.value if event.event_type in ["incident", "shock"] else -event.value * 0.1
    node["pressure"] = round(min(1.0, max(0.0, node.get("pressure", 0.5) + delta * 0.1)), 3)
    entry = {"id": str(uuid.uuid4()), "timestamp": time.time(), **event.dict(), "pressure_after": node["pressure"]}
    EVENTS.append(entry)
    record_decision(DecisionType.ADVISORY, JurisdictionProfile.NSW_COUNCIL, "EPIC", f"event_fusion:{event.event_type}", f"pressure={node['pressure']}")
    return {"event_id": entry["id"], "node_pressure": node["pressure"]}

# ── Engine 2: Predictive Routing ──────────────────────────────────────────────

@epic_router.get("/route/{from_node}/{to_node}")
async def predictive_route(from_node: str, to_node: str):
    """Return best route + fallback between two nodes."""
    import networkx as nx
    G = FLOW_GRAPH
    if from_node not in G or to_node not in G:
        return {"error": "Node not in graph"}
    try:
        primary = nx.shortest_path(G, from_node, to_node, weight="weight")
    except nx.NetworkXNoPath:
        return {"error": "No path found", "from": from_node, "to": to_node}
    # Fallback: second shortest
    try:
        all_paths = list(nx.shortest_simple_paths(G, from_node, to_node, weight="weight"))
        fallback = all_paths[1] if len(all_paths) > 1 else None
    except Exception:
        fallback = None
    record_decision(DecisionType.ADVISORY, JurisdictionProfile.NSW_COUNCIL, "EPIC", f"route:{from_node}->{to_node}", f"path={primary}")
    return {"primary": primary, "fallback": fallback, "from": from_node, "to": to_node}

# ── Engine 3: Resource Allocation Optimizer ───────────────────────────────────

@epic_router.post("/allocate")
async def allocate_resource(req: AllocationRequest):
    """Allocate a resource between nodes, subject to S.A.G.E policy check."""
    check = await policy_check(PolicyCheckRequest(subsystem="EPIC", action=f"allocate:{req.resource_type}"))
    if not check.allowed:
        return {"error": "S.A.G.E blocked allocation", "reason": check.reason, "decision_id": check.decision_id}
    from_node = get_node(req.from_node)
    to_node   = get_node(req.to_node)
    if not from_node or not to_node:
        return {"error": "Invalid node(s)"}
    available = from_node.get("capacity", 0) - from_node.get("allocated", 0)
    if available < req.quantity:
        record_decision(DecisionType.EXCEPTION, JurisdictionProfile.NSW_COUNCIL, "EPIC", "allocate", f"REFUSED — insufficient capacity ({available} < {req.quantity})")
        return {"error": "Insufficient capacity", "available": available, "requested": req.quantity}
    from_node["allocated"] = from_node.get("allocated", 0) + req.quantity
    allocation = {
        "id": str(uuid.uuid4()),
        "timestamp": time.time(),
        "from_node": req.from_node,
        "to_node": req.to_node,
        "resource_type": req.resource_type,
        "quantity": req.quantity,
        "priority": req.priority,
        "sage_decision_id": check.decision_id
    }
    ALLOCATIONS.append(allocation)
    record_decision(DecisionType.DETERMINATION, JurisdictionProfile.NSW_COUNCIL, "EPIC", "allocate", f"ALLOCATED {req.quantity} {req.resource_type}", metadata=allocation)
    return {"allocation": allocation, "remaining_capacity": from_node["capacity"] - from_node["allocated"]}

@epic_router.get("/status")
async def epic_status():
    return {
        "service": "EPIC",
        "events_ingested": len(EVENTS),
        "allocations_made": len(ALLOCATIONS),
        "node_pressures": get_pressure()
    }

@epic_router.get("/events")
async def get_events(limit: int = 50):
    return {"events": EVENTS[-limit:]}

@epic_router.get("/allocations")
async def get_allocations(limit: int = 50):
    return {"allocations": ALLOCATIONS[-limit:]}

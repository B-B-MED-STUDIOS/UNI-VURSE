#!/usr/bin/env python3
"""
Flow Graph — 50-node sovereign pressure and routing network.
Hunter Region scenario: Newcastle hub, Maitland spine, demand nodes.
"""
import networkx as nx
from fastapi import APIRouter

flow_router = APIRouter()

# ── Build Graph ───────────────────────────────────────────────────────────────

FLOW_GRAPH = nx.DiGraph()

# Node registry (mutable, updated by EPIC event fusion)
_NODES = {}

def _add_node(node_id, node_type, label, capacity, priority=1, region="Hunter"):
    data = {
        "id": node_id, "type": node_type, "label": label,
        "capacity": capacity, "allocated": 0, "pressure": 0.2,
        "priority": priority, "region": region,
        "sla_ms": 200 if node_type == "processing_center" else 500
    }
    _NODES[node_id] = data
    FLOW_GRAPH.add_node(node_id, **data)
    return data

# Processing Centers (hubs)
HUBS = [
    ("HUB-NCL",  "Newcastle Port Hub",       1000, 3, "Newcastle"),
    ("HUB-MAI",  "Maitland Spine Hub",         800, 3, "Maitland"),
    ("HUB-CES",  "Cessnock Processing Hub",    600, 2, "Cessnock"),
    ("HUB-MUS",  "Muswellbrook Hub",           500, 2, "Muswellbrook"),
    ("HUB-SIN",  "Singleton Hub",              400, 2, "Singleton"),
    ("HUB-DEN",  "Denman Gateway Hub",         300, 1, "Denman"),
    ("HUB-SCO",  "Scone Regional Hub",         350, 1, "Scone"),
    ("HUB-MER",  "Merriwa Hub",                250, 1, "Merriwa"),
    ("HUB-MUR",  "Muswellbrook Rural Hub",     200, 1, "Muswellbrook"),
    ("HUB-GLO",  "Gloucester Hub",             300, 1, "Gloucester"),
]

# Demand Nodes
DEMAND_NODES = [
    ("DEM-NCL-1", "Newcastle CBD Demand",       200, 3, "Newcastle"),
    ("DEM-NCL-2", "Newcastle Port Demand",       300, 3, "Newcastle"),
    ("DEM-NCL-3", "Hunter Valley Demand",        150, 2, "Newcastle"),
    ("DEM-MAI-1", "Maitland North Demand",       120, 2, "Maitland"),
    ("DEM-MAI-2", "Maitland South Demand",       130, 2, "Maitland"),
    ("DEM-CES-1", "Cessnock North Demand",        90, 2, "Cessnock"),
    ("DEM-CES-2", "Cessnock Winery Demand",       80, 1, "Cessnock"),
    ("DEM-MUS-1", "Muswellbrook Coal Demand",    110, 2, "Muswellbrook"),
    ("DEM-MUS-2", "Muswellbrook Town Demand",     70, 1, "Muswellbrook"),
    ("DEM-SIN-1", "Singleton Industrial",         95, 2, "Singleton"),
    ("DEM-SIN-2", "Singleton Residential",        60, 1, "Singleton"),
    ("DEM-DEN-1", "Denman Agricultural",          50, 1, "Denman"),
    ("DEM-SCO-1", "Scone Equine Demand",          55, 1, "Scone"),
    ("DEM-MER-1", "Merriwa Pastoral",             40, 1, "Merriwa"),
    ("DEM-GLO-1", "Gloucester Timber Demand",     45, 1, "Gloucester"),
    ("DEM-NCL-4", "Newcastle University Demand",  80, 2, "Newcastle"),
    ("DEM-NCL-5", "Hunter Medical Demand",       100, 3, "Newcastle"),
    ("DEM-MAI-3", "Maitland Hospital Demand",     90, 3, "Maitland"),
    ("DEM-SIN-3", "Singleton Army Base",          75, 2, "Singleton"),
    ("DEM-MUS-3", "Muswellbrook Power Station",  120, 3, "Muswellbrook"),
    ("DEM-RUR-1", "Rural North Demand",           35, 1, "Rural"),
    ("DEM-RUR-2", "Rural South Demand",           30, 1, "Rural"),
    ("DEM-RUR-3", "Rural East Demand",            25, 1, "Rural"),
    ("DEM-RUR-4", "Rural West Demand",            28, 1, "Rural"),
    ("DEM-RUR-5", "Rural Central Demand",         32, 1, "Rural"),
    ("DEM-INT-1", "Interstate Gateway",          200, 2, "Interstate"),
    ("DEM-INT-2", "Rail Freight Terminal",        180, 2, "Newcastle"),
    ("DEM-INT-3", "Airport Logistics",           150, 2, "Newcastle"),
    ("DEM-EME-1", "Emergency Services Hub",      100, 3, "Regional"),
    ("DEM-EME-2", "Disaster Recovery Node",       80, 3, "Regional"),
    ("DEM-AGR-1", "Upper Hunter Agriculture",     60, 1, "Upper Hunter"),
    ("DEM-AGR-2", "Lower Hunter Agriculture",     55, 1, "Lower Hunter"),
    ("DEM-MIN-1", "Mining Operations North",     140, 2, "Mining"),
    ("DEM-MIN-2", "Mining Operations South",     130, 2, "Mining"),
    ("DEM-MIN-3", "Mining Logistics",            100, 2, "Mining"),
    ("DEM-HEA-1", "Regional Health Network",      90, 3, "Regional"),
    ("DEM-HEA-2", "Aged Care Network",            70, 2, "Regional"),
    ("DEM-EDU-1", "TAFE & Schools Network",       60, 1, "Regional"),
    ("DEM-CIV-1", "Civic Infrastructure",         80, 2, "Regional"),
    ("DEM-CIV-2", "Council Operations",           65, 2, "Regional"),
]

for (nid, label, cap, pri, reg) in HUBS:
    _add_node(nid, "processing_center", label, cap, pri, reg)

for (nid, label, cap, pri, reg) in DEMAND_NODES:
    _add_node(nid, "demand_node", label, cap, pri, reg)

# ── Edges (hub-to-hub backbone + hub-to-demand spokes) ───────────────────────

EDGES = [
    # Backbone
    ("HUB-NCL", "HUB-MAI", 1), ("HUB-MAI", "HUB-NCL", 1),
    ("HUB-MAI", "HUB-CES", 2), ("HUB-CES", "HUB-MAI", 2),
    ("HUB-MAI", "HUB-SIN", 2), ("HUB-SIN", "HUB-MAI", 2),
    ("HUB-SIN", "HUB-MUS", 2), ("HUB-MUS", "HUB-SIN", 2),
    ("HUB-MUS", "HUB-DEN", 3), ("HUB-DEN", "HUB-SCO", 3),
    ("HUB-SCO", "HUB-MER", 4), ("HUB-NCL", "HUB-GLO", 3),
    ("HUB-GLO", "HUB-MUS", 4), ("HUB-NCL", "HUB-CES", 3),
    # Redundancy cross-links
    ("HUB-CES", "HUB-SIN", 3), ("HUB-MUS", "HUB-SCO", 3),
    # Hub to demand
    ("HUB-NCL", "DEM-NCL-1", 1), ("HUB-NCL", "DEM-NCL-2", 1),
    ("HUB-NCL", "DEM-NCL-3", 2), ("HUB-NCL", "DEM-NCL-4", 2),
    ("HUB-NCL", "DEM-NCL-5", 1), ("HUB-NCL", "DEM-INT-1", 2),
    ("HUB-NCL", "DEM-INT-2", 1), ("HUB-NCL", "DEM-INT-3", 2),
    ("HUB-MAI", "DEM-MAI-1", 1), ("HUB-MAI", "DEM-MAI-2", 1),
    ("HUB-MAI", "DEM-MAI-3", 1), ("HUB-CES", "DEM-CES-1", 1),
    ("HUB-CES", "DEM-CES-2", 2), ("HUB-MUS", "DEM-MUS-1", 1),
    ("HUB-MUS", "DEM-MUS-2", 1), ("HUB-MUS", "DEM-MUS-3", 1),
    ("HUB-SIN", "DEM-SIN-1", 1), ("HUB-SIN", "DEM-SIN-2", 1),
    ("HUB-SIN", "DEM-SIN-3", 1), ("HUB-DEN", "DEM-DEN-1", 1),
    ("HUB-SCO", "DEM-SCO-1", 1), ("HUB-MER", "DEM-MER-1", 1),
    ("HUB-GLO", "DEM-GLO-1", 1),
    # Regional & shared services
    ("HUB-NCL", "DEM-EME-1", 1), ("HUB-MAI", "DEM-EME-2", 1),
    ("HUB-NCL", "DEM-RUR-1", 3), ("HUB-MAI", "DEM-RUR-2", 3),
    ("HUB-CES", "DEM-RUR-3", 3), ("HUB-SIN", "DEM-RUR-4", 3),
    ("HUB-MUS", "DEM-RUR-5", 3), ("HUB-SIN", "DEM-AGR-1", 2),
    ("HUB-CES", "DEM-AGR-2", 2), ("HUB-SIN", "DEM-MIN-1", 1),
    ("HUB-MUS", "DEM-MIN-2", 1), ("HUB-MUS", "DEM-MIN-3", 1),
    ("HUB-NCL", "DEM-HEA-1", 1), ("HUB-MAI", "DEM-HEA-2", 1),
    ("HUB-CES", "DEM-EDU-1", 2), ("HUB-MAI", "DEM-CIV-1", 1),
    ("HUB-NCL", "DEM-CIV-2", 1),
]

for (src, dst, w) in EDGES:
    FLOW_GRAPH.add_edge(src, dst, weight=w)

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_node(node_id: str) -> dict:
    return _NODES.get(node_id)

def get_pressure() -> dict:
    return {nid: n["pressure"] for nid, n in _NODES.items()}

# ── Routes ────────────────────────────────────────────────────────────────────

@flow_router.get("/graph")
async def graph_summary():
    return {
        "nodes": len(FLOW_GRAPH.nodes),
        "edges": len(FLOW_GRAPH.edges),
        "processing_centers": [n for n, d in FLOW_GRAPH.nodes(data=True) if d.get("type") == "processing_center"],
        "demand_nodes": [n for n, d in FLOW_GRAPH.nodes(data=True) if d.get("type") == "demand_node"],
    }

@flow_router.get("/nodes")
async def list_nodes():
    return {"nodes": list(_NODES.values())}

@flow_router.get("/nodes/{node_id}")
async def get_node_detail(node_id: str):
    node = get_node(node_id)
    if not node:
        return {"error": f"Node {node_id} not found"}
    neighbors = list(FLOW_GRAPH.successors(node_id))
    return {**node, "neighbors": neighbors}

@flow_router.get("/pressure")
async def pressure_map():
    nodes = list(_NODES.values())
    high  = [n for n in nodes if n["pressure"] >= 0.7]
    med   = [n for n in nodes if 0.4 <= n["pressure"] < 0.7]
    low   = [n for n in nodes if n["pressure"] < 0.4]
    return {"high": high, "medium": med, "low": low}

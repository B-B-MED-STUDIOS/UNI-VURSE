#!/usr/bin/env python3
"""
WORLDVIEW — Operator & Governance Console
Real-time pressure dashboard, decision audit viewer, S.A.G.E governance panel.
"""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from flow.graph import _NODES, FLOW_GRAPH, get_pressure
from sage.engine import DECISION_LOG, SUBSYSTEM_REGISTRY, _verify_chain
from epic.engine import EVENTS, ALLOCATIONS
from epic_os.runtime import AUDIT_CHAIN, SYSTEM_STATE, verify_audit_chain

worldview_router = APIRouter()

@worldview_router.get("/", response_class=HTMLResponse)
async def worldview_console():
    pressures   = get_pressure()
    high_nodes  = [nid for nid, p in pressures.items() if p >= 0.7]
    decisions   = DECISION_LOG[-5:]
    allocations = ALLOCATIONS[-5:]
    sage_ok     = _verify_chain()
    epicos_ok   = verify_audit_chain()
    mode        = SYSTEM_STATE["mode"]

    decision_rows = "".join([
        f"<tr><td>{d['decision_type']}</td><td>{d['subsystem']}</td><td>{d['action'][:40]}</td><td>{d['outcome'][:40]}</td></tr>"
        for d in reversed(decisions)
    ])
    alloc_rows = "".join([
        f"<tr><td>{a['from_node']}</td><td>{a['to_node']}</td><td>{a['resource_type']}</td><td>{a['quantity']}</td></tr>"
        for a in reversed(allocations)
    ])
    high_html = "".join([f"<span class='tag danger'>{n}</span>" for n in high_nodes]) or "<span class='tag ok'>None</span>"
    subsys_html = "".join([
        f"<span class='tag {'ok' if v['state'] in ['Operational','Legally-Bound'] else 'warn'}'>{k}: {v['state']}</span>"
        for k, v in SUBSYSTEM_REGISTRY.items()
    ])

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>WORLDVIEW — BUILT BY M.E.D</title>
        <meta http-equiv="refresh" content="10">
        <style>
            * {{ box-sizing: border-box; }}
            body {{ font-family: 'Courier New', monospace; background: #080c10; color: #c8d8e8; margin: 0; padding: 0; }}
            header {{ background: #0d1117; border-bottom: 2px solid #00ff88; padding: 18px 32px; display: flex; justify-content: space-between; align-items: center; }}
            header h1 {{ color: #fff; font-size: 1.1rem; margin: 0; letter-spacing: 2px; }}
            .mode {{ background: #00ff8822; color: #00ff88; border: 1px solid #00ff88; padding: 4px 12px; font-size: 0.85rem; }}
            .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; padding: 24px 32px; }}
            .card {{ background: #0d1117; border: 1px solid #1c2a3a; padding: 18px; }}
            .card h2 {{ color: #00ff88; font-size: 0.85rem; letter-spacing: 1px; margin: 0 0 12px; }}
            .kpi-row {{ display: flex; gap: 16px; margin-bottom: 14px; }}
            .kpi {{ background: #0a1520; border: 1px solid #1c2a3a; padding: 10px 18px; flex: 1; text-align: center; }}
            .kpi-val {{ font-size: 1.6rem; color: #fff; font-weight: bold; }}
            .kpi-label {{ font-size: 0.7rem; color: #66aacc; letter-spacing: 1px; }}
            .kpi.ok {{ border-color: #00ff88; }}
            .kpi.warn {{ border-color: #ffcc00; }}
            .kpi.bad {{ border-color: #ff4455; }}
            table {{ width: 100%; border-collapse: collapse; font-size: 0.8rem; }}
            th {{ color: #66aacc; text-align: left; padding: 4px 8px; border-bottom: 1px solid #1c2a3a; }}
            td {{ padding: 4px 8px; border-bottom: 1px solid #0d1825; }}
            .tag {{ display: inline-block; padding: 2px 8px; margin: 2px; font-size: 0.75rem; border-radius: 2px; }}
            .tag.ok {{ background: #00ff8822; color: #00ff88; border: 1px solid #00ff88; }}
            .tag.warn {{ background: #ffcc0022; color: #ffcc00; border: 1px solid #ffcc00; }}
            .tag.danger {{ background: #ff445522; color: #ff4455; border: 1px solid #ff4455; }}
            .chain {{ font-size: 0.75rem; padding: 4px 10px; border-radius: 2px; }}
            .chain.ok {{ background: #00ff8820; color: #00ff88; }}
            .chain.bad {{ background: #ff445520; color: #ff4455; }}
            footer {{ text-align: center; color: #334455; font-size: 0.7rem; padding: 16px; border-top: 1px solid #1c2a3a; }}
        </style>
    </head>
    <body>
        <header>
            <h1>WORLDVIEW // BUILT BY M.E.D Studios — Sovereign Systems Ecosystem</h1>
            <span class="mode">MODE: {mode}</span>
        </header>

        <div class="kpi-row" style="padding: 16px 32px 0;">
            <div class="kpi {'ok' if len(EVENTS)==0 else 'warn'}"><div class="kpi-label">EVENTS</div><div class="kpi-val">{len(EVENTS)}</div></div>
            <div class="kpi {'ok' if len(ALLOCATIONS)>0 else ''}"><div class="kpi-label">ALLOCATIONS</div><div class="kpi-val">{len(ALLOCATIONS)}</div></div>
            <div class="kpi {'ok' if len(high_nodes)==0 else 'bad'}"><div class="kpi-label">HIGH PRESSURE</div><div class="kpi-val">{len(high_nodes)}</div></div>
            <div class="kpi {'ok' if len(DECISION_LOG)>=0 else ''}"><div class="kpi-label">S.A.G.E DECISIONS</div><div class="kpi-val">{len(DECISION_LOG)}</div></div>
            <div class="kpi {'ok' if sage_ok and epicos_ok else 'bad'}"><div class="kpi-label">AUDIT CHAIN</div><div class="kpi-val">{'✓' if sage_ok and epicos_ok else '✗'}</div></div>
        </div>

        <div class="grid">
            <div class="card">
                <h2>▸ S.A.G.E SUBSYSTEMS</h2>
                {subsys_html}
                <br/><br/>
                <span class="chain {'ok' if sage_ok else 'bad'}">SAGE CHAIN: {'VERIFIED' if sage_ok else 'COMPROMISED'}</span>
                <span class="chain {'ok' if epicos_ok else 'bad'}" style="margin-left:8px">EPICOS CHAIN: {'VERIFIED' if epicos_ok else 'COMPROMISED'}</span>
            </div>

            <div class="card">
                <h2>▸ HIGH-PRESSURE NODES</h2>
                {high_html}
            </div>

            <div class="card">
                <h2>▸ RECENT S.A.G.E DECISIONS</h2>
                <table>
                    <tr><th>Type</th><th>Subsystem</th><th>Action</th><th>Outcome</th></tr>
                    {decision_rows or '<tr><td colspan=4 style="color:#334">No decisions yet</td></tr>'}
                </table>
            </div>

            <div class="card">
                <h2>▸ RECENT ALLOCATIONS</h2>
                <table>
                    <tr><th>From</th><th>To</th><th>Resource</th><th>Qty</th></tr>
                    {alloc_rows or '<tr><td colspan=4 style="color:#334">No allocations yet</td></tr>'}
                </table>
            </div>
        </div>

        <footer>BUILT BY M.E.D Studios · EPIC is the intelligence tunnel · S.A.G.E is the law above it · Auto-refresh: 10s</footer>
    </body>
    </html>
    """

@worldview_router.get("/api/summary")
async def summary_api():
    pressures = get_pressure()
    return {
        "nodes": len(_NODES),
        "edges": len(FLOW_GRAPH.edges),
        "events": len(EVENTS),
        "allocations": len(ALLOCATIONS),
        "decisions": len(DECISION_LOG),
        "audit_entries": len(AUDIT_CHAIN),
        "high_pressure_nodes": [nid for nid, p in pressures.items() if p >= 0.7],
        "mode": SYSTEM_STATE["mode"],
        "sage_chain_verified": _verify_chain(),
        "epicos_chain_verified": verify_audit_chain()
    }

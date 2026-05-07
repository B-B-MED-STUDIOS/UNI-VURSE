#!/usr/bin/env python3
"""
BUILT BY M.E.D Studios — Sovereign Systems Ecosystem
Single-entry prototype runtime.
EPIC is the intelligence tunnel. S.A.G.E is the law above it.
"""
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from sage.engine import sage_router
from epic.engine import epic_router
from epic_os.runtime import epicos_router
from flow.graph import flow_router
from worldview.console import worldview_router

app = FastAPI(
    title="BUILT BY M.E.D — Sovereign Systems Ecosystem",
    version="1.0.0",
    description="EPIC // S.A.G.E Sovereign Platform Prototype"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(sage_router,      prefix="/sage",      tags=["S.A.G.E"])
app.include_router(epic_router,      prefix="/epic",      tags=["EPIC"])
app.include_router(epicos_router,    prefix="/epicos",    tags=["EPIC.OS"])
app.include_router(flow_router,      prefix="/flow",      tags=["Flow Graph"])
app.include_router(worldview_router, prefix="/worldview", tags=["WORLDVIEW"])

@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>BUILT BY M.E.D — Sovereign Systems Ecosystem</title>
        <style>
            body { font-family: monospace; background: #0a0a0a; color: #00ff88; padding: 40px; }
            h1 { color: #ffffff; }
            a { color: #00ff88; margin-right: 20px; }
            .tag { background: #111; border: 1px solid #00ff88; padding: 4px 10px; margin: 4px; display: inline-block; }
        </style>
    </head>
    <body>
        <h1>BUILT BY M.E.D Studios</h1>
        <p>Sovereign Systems Ecosystem — Prototype v1.0.0</p>
        <p>EPIC is the intelligence tunnel. S.A.G.E is the law above it.</p>
        <br/>
        <span class="tag">S.A.G.E — Governance</span>
        <span class="tag">EPIC — Intelligence</span>
        <span class="tag">EPIC.OS — Runtime</span>
        <span class="tag">Flow — Graph</span>
        <span class="tag">WORLDVIEW — Console</span>
        <br/><br/>
        <a href="/docs">API Docs</a>
        <a href="/sage/status">S.A.G.E Status</a>
        <a href="/epic/status">EPIC Status</a>
        <a href="/epicos/status">EPIC.OS Status</a>
        <a href="/flow/graph">Flow Graph</a>
        <a href="/worldview/">WORLDVIEW Console</a>
    </body>
    </html>
    """

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

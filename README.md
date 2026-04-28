# Sovereign Systems Ecosystem

**BUILT BY M.E.D Studios**

A sovereign, self-governing operational platform composed of five integrated services:

| Service | Port | Role |
|---|---|---|
| **EPIC** | 8001 | Data ingestion & intelligence layer |
| **S.A.G.E** | 8002 | Policy governance engine |
| **EPIC.OS** | 8003 | Agent orchestration & control plane |
| **Flow Graph** | 8004 | Network topology & infrastructure mapping |
| **WORLDVIEW** | 3000 | Unified dashboard & visualisation |

## Architecture

See [`docs/adr/0001-initial-architecture.md`](docs/adr/0001-initial-architecture.md) for the foundational architecture decision record covering framework selection (FastAPI/Pydantic), database strategy, policy evaluation, CI/CD, and governance standards.

## Quick Start

See [`docs/QUICK-START.md`](docs/QUICK-START.md) for full setup, verification, common operations, and troubleshooting.

```bash
cd /home/ubuntu/built-by-med-ecosystem
docker-compose -f docker/docker-compose.yml up -d
```

## Stack

- **Runtime:** Python 3 (FastAPI), Node.js
- **Persistence:** PostgreSQL, Redis, Neo4j
- **Containerisation:** Docker / Docker Compose
- **CI:** GitHub Actions

---

© 2026 BUILT BY M.E.D Studios. All rights reserved.

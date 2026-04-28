# BUILT BY M.E.D Ecosystem – Quick Start Guide

## 1. Prerequisites

```bash
# Verify Docker and Docker Compose are installed
docker --version
docker-compose --version

# Verify Python and Node.js
python3 --version
node --version
```

## 2. Start the Ecosystem

```bash
cd /home/ubuntu/built-by-med-ecosystem

# Start all services
docker-compose -f docker/docker-compose.yml up -d

# Wait for services to be healthy (2-3 minutes)
docker-compose -f docker/docker-compose.yml ps
```

## 3. Verify Services

```bash
# Check EPIC
curl http://localhost:8001/health

# Check S.A.G.E
curl http://localhost:8002/health

# Check EPIC.OS
curl http://localhost:8003/health

# Check Flow Graph
curl http://localhost:8004/health

# Access WORLDVIEW
open http://localhost:3000
```

## Common Operations

### Ingest Data into EPIC

```bash
curl -X POST http://localhost:8001/data/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "id": "source_001",
    "name": "Test Source",
    "type": "sensor",
    "classification": "operational",
    "last_updated": "2026-04-28T00:00:00Z"
  }'
```

### Create a Policy in S.A.G.E

```bash
curl -X POST http://localhost:8002/policies/create \
  -H "Content-Type: application/json" \
  -d '{
    "id": "policy_001",
    "name": "Test Policy",
    "description": "Test policy",
    "status": "active",
    "version": 1,
    "created_at": "2026-04-28T00:00:00Z",
    "updated_at": "2026-04-28T00:00:00Z",
    "rules": []
  }'
```

### Register an Agent in EPIC.OS

```bash
curl -X POST http://localhost:8003/agents/register \
  -H "Content-Type: application/json" \
  -d '{
    "id": "agent_001",
    "name": "Test Agent",
    "type": "monitoring",
    "status": "registered",
    "capabilities": ["monitoring"],
    "registered_at": "2026-04-28T00:00:00Z",
    "last_heartbeat": "2026-04-28T00:00:00Z",
    "performance_metrics": {}
  }'
```

### Create a Network Node in Flow Graph

```bash
curl -X POST http://localhost:8004/nodes/create \
  -H "Content-Type: application/json" \
  -d '{
    "id": "node_001",
    "name": "Test Node",
    "type": "junction",
    "network_type": "infrastructure",
    "location": [-33.8688, 151.2093],
    "capacity": 1000.0,
    "current_load": 0.0,
    "metadata": {}
  }'
```

## Stopping Services

```bash
# Stop all services
docker-compose -f docker/docker-compose.yml down

# Stop and remove volumes
docker-compose -f docker/docker-compose.yml down -v
```

## Troubleshooting

### Services Won't Start

```bash
# Check logs
docker-compose -f docker/docker-compose.yml logs

# Check specific service
docker-compose -f docker/docker-compose.yml logs med-epic

# Restart services
docker-compose -f docker/docker-compose.yml restart
```

### Port Already in Use

```bash
# Find process using port
lsof -i :8001

# Kill process
kill -9 <PID>
```

### Database Connection Issues

```bash
# Check PostgreSQL
docker exec med-postgres psql -U med_admin -d med_ecosystem -c "SELECT 1"

# Check Redis
docker exec med-redis redis-cli ping

# Check Neo4j
curl -u neo4j:med_neo4j_password_2026 http://localhost:7474/db/neo4j/
```

## Next Steps

1. Explore WORLDVIEW: Open `http://localhost:3000` in your browser
2. Read Documentation: See `/docs` directory for detailed guides
3. Run Integration Tests: Check `/scripts` for test scripts
4. Deploy to Production: Follow `/docs/DEPLOYMENT.md`

## Documentation Index

- `README.md` — Project overview
- `docs/ARCHITECTURE.md` — System architecture
- `docs/API_REFERENCE.md` — Complete API documentation
- `docs/DEPLOYMENT.md` — Deployment guide
- `docs/INTEGRATION.md` — Service integration guide

---

**Version:** 1.0  
**Last Updated:** 2026-04-28

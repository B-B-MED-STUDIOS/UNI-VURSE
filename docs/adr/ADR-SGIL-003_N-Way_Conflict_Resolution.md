# ADR-SGIL-003: N-Way Conflict Resolution

**Status:** Proposed  
**Deciders:** Creator Authority — BUILT BY M.E.D Studios  
**Date:** 2026-05-02  
**Depends On:** ADR-SGIL-001, ADR-SGIL-002  
**Document Reference:** Annex A Volume One, A.24.9.5  
**Blocker For:** Production deployment of CDAP where 3+ government bodies hold active directives in any single licensed territory  

---

## Context

ADR-SGIL-002 defines pairwise (2-directive) conflict resolution via CDAP. Its risks register explicitly flags N-way conflicts — three or more simultaneously active directives sharing overlapping scope — as unhandled and deferred.

Pairwise resolution is insufficient for N-way conflicts for three reasons:

1. **Sequential pairwise reduction is order-dependent.** Resolving (A vs B) then (winner vs C) may produce a different outcome than (A vs C) then (winner vs B). An order-dependent resolution is not deterministic from the perspective of the issuing authorities.
2. **Suspension clocks compound.** If three pairwise resolutions are chained, the total suspension time may exceed E3’s 10-minute window before the final resolution is reached.
3. **Territorial partition across N directives is combinatorially complex.** With N directives, territorial overlap forms a Venn diagram with up to 2ᴺ−1 non-empty regions. Pathway 2 of CDAP handles 2-directive partition only.

This ADR defines a deterministic, suspension-clock-aware N-way resolution protocol that handles all three failure modes.

---

## Decision

Extend CDAP with an N-Way Resolution Engine (NRE) that activates when three or more directives enter simultaneous conflict. NRE operates as a replacement for, not an extension of, sequential pairwise CDAP. When NRE activates, pairwise CDAP is suspended for the conflicting directive set and NRE assumes sole control of the resolution process.

---

## N-Way Conflict Detection

### Activation Threshold

NRE activates when CDAP’s conflict detection identifies three or more directives that form a **conflict cluster** — a set of directives where every directive in the set conflicts with at least one other directive in the set (graph connectivity, not full clique required).

```python
from pydantic import BaseModel, UUID4
from typing import List, Dict, Set
from datetime import datetime
from enum import Enum

class NWayConflictCluster(BaseModel):
    cluster_id: UUID4
    directive_ids: List[UUID4]           # All directives in the cluster (N >= 3)
    conflict_graph: Dict[str, List[str]] # Adjacency list: directive_id -> [conflicting_ids]
    affected_territories: List[str]
    affected_layers: List[str]
    detected_at: datetime
    suspension_expires_at: datetime
    status: str  # "detected" | "nre_active" | "resolved" | "escalated"
    resolution_map: Dict[str, str] | None = None  # territory -> prevailing_directive_id
```

### Conflict Graph Construction

When N directives are simultaneously active in overlapping scope, NRE builds a directed conflict graph:

- **Nodes:** Each directive is a node
- **Edges:** A directed edge from A → B means A takes precedence over B under the ADR-SGIL-002 Authority Precedence Hierarchy
- **Weight:** Edge weight = authority rank difference (higher = more decisive)

The conflict graph is constructed once at NRE activation and is immutable for the duration of the resolution process.

---

## N-Way Resolution Algorithm

NRE applies a three-step deterministic algorithm. Steps execute in sequence; if a step produces a complete resolution it stops. If not, it proceeds to the next step.

### Step 1 — Topological Sort Resolution

If the conflict graph is a **directed acyclic graph (DAG)**, a topological sort produces a complete, unambiguous precedence order across all N directives. The highest-ranked directive in topological order prevails globally (or per-territory if scopes differ).

- No cycles → DAG → topological sort → deterministic resolution
- Resolution completes within 60 seconds, no human intervention
- All losing directives marked `suspended_by_nre_precedence`
- Full ConflictCluster record updated and logged

This handles the most common N-way case: directives from different jurisdiction levels (federal > state > council) where rank ordering is unambiguous.

### Step 2 — Territorial Partition Mapping

If the conflict graph contains **cycles** (equal-rank authorities in the same jurisdiction tier) but directives have non-identical territorial scopes, NRE decomposes the territory space into disjoint regions:

1. Compute the territory intersection lattice — all unique non-empty intersections of the N territorial scope sets
2. For each region in the lattice, identify which directives apply to that region
3. Apply Step 1 (topological sort) within each region independently
4. Regions with only one applicable directive are resolved immediately
5. Regions where cycles remain are isolated and escalated to Creator Authority (Step 3) while all other regions resolve

This ensures the maximum possible territory is resolved automatically, minimising the scope sent to Creator escalation.

```python
from itertools import combinations

def compute_territory_lattice(directive_scopes: Dict[str, Set[str]]) -> Dict[frozenset, Set[str]]:
    """
    Returns a mapping from directive subsets -> exclusive territory regions.
    Each region is territory covered by exactly that subset of directives.
    """
    all_territories: Set[str] = set().union(*directive_scopes.values())
    lattice: Dict[frozenset, Set[str]] = {}

    for territory in all_territories:
        covering = frozenset(
            d_id for d_id, scope in directive_scopes.items()
            if territory in scope
        )
        if covering not in lattice:
            lattice[covering] = set()
        lattice[covering].add(territory)

    return lattice
```

### Step 3 — Creator Authority Resolution (NRE Escalation)

Any territories or layers not resolved by Steps 1 and 2 are escalated to Creator Authority as a single NRE Escalation Package:

```json
{
  "cluster_id": "uuid",
  "unresolved_regions": [
    {
      "territories": ["territory_x"],
      "conflicting_directives": ["uuid_a", "uuid_b"],
      "conflict_type": "same_rank_cycle",
      "authority_ranks": {"uuid_a": 3, "uuid_b": 3}
    }
  ],
  "already_resolved_regions": [
    {
      "territories": ["territory_y", "territory_z"],
      "prevailing_directive": "uuid_c",
      "resolution_step": "topological_sort"
    }
  ],
  "suspension_clock_remaining_seconds": 480,
  "succession_fallback_at": "ISO8601"
}
```

Creator issues a single Resolution Instrument covering all unresolved regions. If Creator does not respond before `succession_fallback_at`, Succession Logic (A.7.4) activates across all remaining unresolved regions simultaneously.

---

## Suspension Clock Management

N-way conflicts use the same clock tiers as CDAP (E1: 2h, E2: 30min, E3: 10min) based on the **highest emergency level among all directives in the cluster**. NRE is required to complete Steps 1 and 2 within **50% of the suspension window** to guarantee time remains for Creator escalation and acknowledgement if Step 3 is required.

| Highest Level | Suspension Window | NRE Steps 1+2 Deadline | Creator Escalation Window |
|--------------|------------------|------------------------|---------------------------|
| E1 | 120 min | 60 min | 60 min |
| E2 | 30 min | 15 min | 15 min |
| E3 | 10 min | 5 min | 5 min |

If NRE Steps 1+2 do not complete within the NRE deadline (e.g., due to lattice computation time on very large territory sets), NRE must immediately escalate the full unresolved cluster to Creator without completing Step 2. This is a hard timeout — no exceptions.

---

## Cycle Detection and Hard Escalation

A cycle in the conflict graph means two or more directives of equal authority rank cover the same territory with incompatible instructions and neither can be automatically preferred. This is the only case in the entire SGIL/CDAP/NRE stack where the System cannot self-resolve.

Hard rules for cycles:

- Cycles are never resolved by timestamp tiebreaker at E2/E3 level — timestamp precedence applies only at E1 and for non-emergency directives
- A cycle involving a federal directive and another federal directive of equal rank is always escalated to Creator — the System never chooses between two federal authorities
- A cycle is logged with `conflict_type: "irresolvable_cycle"` and the full graph structure is included in the escalation package for Creator’s analysis

---

## Kafka Topic Extensions

| Topic | Purpose |
|-------|---------|
| `sgil.nre.cluster_detected` | Published when NWayConflictCluster is created (N ≥ 3) |
| `sgil.nre.graph_constructed` | Published when conflict graph adjacency list is finalised |
| `sgil.nre.step1_resolved` | Published when topological sort produces full or partial resolution |
| `sgil.nre.step2_resolved` | Published when territorial partition produces full or partial resolution |
| `sgil.nre.escalated` | Published when unresolved regions are sent to Creator Authority |
| `sgil.nre.resolved` | Published when full cluster resolution is complete |

---

## PostgreSQL Schema Extensions

```sql
CREATE TABLE sgil.nre_clusters (
    cluster_id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    directive_ids           UUID[]    NOT NULL,
    conflict_graph          JSONB     NOT NULL,  -- adjacency list
    affected_territories    JSONB     NOT NULL,
    affected_layers         JSONB     NOT NULL,
    detected_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    suspension_expires_at   TIMESTAMPTZ NOT NULL,
    nre_deadline_at         TIMESTAMPTZ NOT NULL,  -- 50% of suspension window
    status                  TEXT      NOT NULL DEFAULT 'detected',
    step1_outcome           JSONB,    -- topological sort result
    step2_outcome           JSONB,    -- territory lattice partition result
    escalation_package      JSONB,    -- sent to Creator if Step 3 required
    resolution_map          JSONB,    -- territory -> prevailing_directive_id (final)
    resolution_instrument_id UUID,
    resolved_by             TEXT,     -- "nre_auto" | "creator" | "succession"
    resolved_at             TIMESTAMPTZ,
    audit_hash              TEXT      NOT NULL
);

-- Append-only
CREATE RULE no_update_nre AS ON UPDATE TO sgil.nre_clusters DO INSTEAD NOTHING;
CREATE RULE no_delete_nre  AS ON DELETE  TO sgil.nre_clusters DO INSTEAD NOTHING;

-- View: active clusters exceeding NRE deadline (monitoring alert)
CREATE VIEW sgil.nre_overdue AS
    SELECT * FROM sgil.nre_clusters
    WHERE status NOT IN ('resolved')
      AND nre_deadline_at < NOW();
```

---

## Endpoint Extensions

```
POST   /api/sgil/nre/clusters                    Internal — register new NWayConflictCluster
GET    /api/sgil/nre/clusters/{id}               Retrieve cluster status, graph, and resolution map
GET    /api/sgil/nre/clusters/{id}/graph         Return conflict graph adjacency list + cycle annotations
POST   /api/sgil/nre/clusters/{id}/resolve       Creator/Succession resolution submission
GET    /api/sgil/nre/clusters                    List all active clusters (Creator/audit access only)
```

---

## Integration with CDAP

NRE is an extension of CDAP, not a replacement of the full module. The integration boundary is:

| Condition | Handler |
|-----------|---------|
| 2 conflicting directives | CDAP (ADR-SGIL-002) |
| 3+ directives forming a conflict cluster | NRE (this ADR) |
| NRE partially resolves a cluster, remainder is 2 directives | Hand off to CDAP for final pairwise resolution |
| NRE partially resolves a cluster, remainder is 1 directive | No conflict — mark resolved |

This ensures CDAP and NRE are composable without overlap.

---

## Immutability Constraints

All constraints from ADR-SGIL-002 apply. Additionally:

- The conflict graph adjacency list is immutable once constructed — new directives arriving after NRE activation for a cluster are handled as a new cluster, not merged into the active one
- Step outcomes (Step 1, Step 2 results) are append-only — a step that has executed cannot be re-run or reversed
- Timestamp tiebreaking is prohibited at E2/E3 level — any attempt to invoke it at these levels is logged as an integrity violation

---

## Consequences

### Positive

- Closes the N-way conflict gap flagged in ADR-SGIL-001 and ADR-SGIL-002
- Deterministic algorithm — topological sort and territory lattice are mathematically unambiguous given a fixed conflict graph
- Suspension clock discipline (50% NRE deadline) guarantees Creator always has time to act
- Composable with CDAP — no duplication of pairwise resolution logic
- Graph construction + Step 1 fast enough to meet E3’s 5-minute NRE deadline for realistic cluster sizes (N ≤ 20 directives)

### Risks and Open Items

| Risk | Severity | Mitigation |
|------|----------|------------|
| Territory lattice computation is O(2ᴺ) in the worst case — infeasible for N > ~25 | Medium | In practice, government directive clusters will not exceed N=10. Instrument a cluster-size circuit breaker: if N > 15, skip Step 2 and go directly to Creator escalation |
| NRE hard-timeout failure (Steps 1+2 exceed 50% window) triggers immediate Creator escalation with no partial resolution — may overwhelm Creator under sustained multi-body conflict | Medium | Pre-define Succession Authority activation as automatic at E3 if Creator has not acknowledged within 3 minutes |
| Conflict graph constructed at NRE activation is immutable — a late-arriving directive that would resolve a cycle is ignored | Low | Acceptable trade-off for determinism. Document this behaviour explicitly in operator runbooks |
| `sgil.nre_overdue` monitoring view requires active alerting pipeline — silent if not wired to ops | Low | Wire to PagerDuty or equivalent as part of SGIL go-live checklist |

---

## Related Documents

- ADR-SGIL-001 — Sovereign Government Interface Layer
- ADR-SGIL-002 — Conflicting Directive Arbitration Protocol
- Annex A Volume One — A.7.4 Succession Logic
- Annex A Volume One — A.18.2 Fallback Protocols
- Annex A Volume One — A.24.9.5 N-Way Conflict Protocol

---

*This ADR is binding upon all licensees, operators, and administrators. It is a prerequisite for production deployment of CDAP in any territory where three or more government bodies hold active directive authority. Creator Authority acknowledgement required before implementation.*

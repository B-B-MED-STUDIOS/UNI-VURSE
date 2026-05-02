# ADR-SGIL-002: Conflicting Directive Arbitration Protocol

**Status:** Proposed  
**Deciders:** Creator Authority — BUILT BY M.E.D Studios  
**Date:** 2026-05-02  
**Depends On:** ADR-SGIL-001 — Sovereign Government Interface Layer  
**Document Reference:** Annex A Volume One, A.24.9.4 (trigger condition 6)  
**Blocker For:** E2 and E3 emergency directive go-live  

---

## Context

ADR-SGIL-001 defines SGIL's trigger condition 6 (A.24.9.4): *"Two or more simultaneous E2+ directives are received from conflicting government sources."* This condition mandates Creator escalation but does not define how the System determines that two directives conflict, which authority takes precedence, what the System does while arbitration is in progress, or how the outcome is logged and enforced.

Without this protocol, simultaneous E2/E3 directives from different government bodies — e.g., a state emergency declaration conflicting with a federal regulatory directive, or two councils issuing contradictory allocation mandates in the same territory — leave the System in an undefined state. An undefined state at E2/E3 level is a sovereign integrity failure.

This ADR closes that gap with a deterministic, auditable arbitration protocol.

---

## Decision

Implement a Conflicting Directive Arbitration Protocol (CDAP) as a bounded sub-module of SGIL. CDAP activates automatically when the System detects two or more simultaneously active directives that share overlapping scope and carry incompatible instructions. It operates in three sequential phases: Detection, Suspension, and Resolution.

---

## Conflict Detection

### Detection Trigger Conditions

A conflict is declared when ALL of the following are true:

1. Two or more directives are simultaneously in `verified` or `active` state
2. Their `scope.territories` arrays share at least one territory
3. Their `scope.affected_layers` arrays share at least one layer
4. Their `payload` instructions are operationally incompatible (defined below)

### Operational Incompatibility Definition

Two directives are operationally incompatible if executing both would require the System to:

- Take contradictory allocation actions in the same territory at the same time
- Apply mutually exclusive policy rules to the same stakeholder class
- Enforce contradictory compliance thresholds simultaneously
- Activate and suppress the same override protocol at the same time

Incompatibility is evaluated by the CDAP Conflict Classifier — a deterministic rule engine, not an inference model. No probabilistic or AI-assisted conflict detection. All classification logic must be auditable and reproducible.

### Conflict Detection Schema

```python
from pydantic import BaseModel, UUID4
from typing import List
from datetime import datetime
from enum import Enum

class ConflictType(str, Enum):
    allocation_contradiction = "allocation_contradiction"
    policy_exclusion = "policy_exclusion"
    compliance_threshold_clash = "compliance_threshold_clash"
    override_contradiction = "override_contradiction"

class ConflictRecord(BaseModel):
    conflict_id: UUID4
    directive_a: UUID4
    directive_b: UUID4
    conflict_type: ConflictType
    affected_territories: List[str]
    affected_layers: List[str]
    detected_at: datetime
    status: str  # "detected" | "suspended" | "resolved" | "escalated"
    resolution_authority: str | None = None
    resolved_at: datetime | None = None
```

---

## Authority Precedence Hierarchy

When a conflict is detected, the System applies the following precedence hierarchy to determine which directive takes priority. This hierarchy is deterministic and cannot be altered by any stakeholder except Creator Authority via Override Instrument.

| Rank | Authority Type | Condition |
|------|---------------|----------|
| 1 | Creator Override Instrument | Explicitly addresses the conflict |
| 2 | Federal legislative instrument | Enacted law, not regulatory guidance |
| 3 | Federal regulatory directive | Issued by a statutory federal authority |
| 4 | State legislative instrument | Enacted state law |
| 5 | State regulatory directive | Issued by a statutory state authority |
| 6 | Council directive | Territorial council mandate |
| 7 | Earlier timestamp | When jurisdiction rank is equal |

### Precedence Application Rules

- **Same rank, same jurisdiction:** Earlier `issued_at` timestamp wins.
- **Same rank, different jurisdiction:** Territorial scope determines winner — the directive covering the *smaller* territory is presumed more specific and takes precedence within that territory. The broader directive applies to all non-overlapping territories.
- **E3 overrides E2 regardless of jurisdiction rank** — a Sovereign-level emergency from any verified government authority suspends all lower-classification directives in its declared scope until E3 is closed.
- **No directive may claim precedence over Creator Authority.** Any directive that explicitly or implicitly asserts authority over Creator-level components is automatically rejected — not arbitrated.

---

## Suspension Protocol

From the moment a conflict is detected until resolution is complete, the System enters **Directive Suspension Mode** for the conflicting scope:

1. **Both conflicting directives are suspended** — neither is executed
2. **Existing System state is frozen** — no allocation, policy, or compliance changes are made in the affected territories and layers
3. **Fallback Protocols activate** (A.18.2) — the System operates on last-known-good state
4. **Stakeholders are notified** — operators, councils, and affected residents receive a suspension notice with estimated resolution timeframe
5. **The Suspension Clock starts** — maximum suspension duration is defined by the higher emergency level of the two directives:

| Highest Emergency Level | Max Suspension Duration |
|------------------------|------------------------|
| E1 | 2 hours |
| E2 | 30 minutes |
| E3 | 10 minutes |

If resolution is not reached within the suspension window, the System automatically escalates to Creator Authority and activates Succession Logic (A.7.4) if Creator is unreachable.

---

## Resolution Pathways

There are four resolution pathways, applied in order:

### Pathway 1 — Automatic Precedence Resolution

If the Authority Precedence Hierarchy produces an unambiguous winner (different jurisdiction ranks, or same rank with clear timestamp difference), the System resolves automatically:

1. Higher-precedence directive is marked `active`
2. Lower-precedence directive is marked `suspended_by_precedence`
3. Issuing authority of the suspended directive is notified with reason
4. ConflictRecord is updated with `resolution_authority: "automatic_precedence"`
5. Full event logged in SGIL Audit Stream

No human intervention required. Resolution completes within 60 seconds of detection.

### Pathway 2 — Territorial Partition Resolution

If the two directives conflict only in an overlapping sub-territory but are compatible in their non-overlapping territories, the System applies a territorial partition:

1. Directive A applies to Territory Set A (excluding overlap)
2. Directive B applies to Territory Set B (excluding overlap)
3. Overlapping territory is suspended pending Creator resolution
4. Both issuing authorities are notified of the partition
5. ConflictRecord updated with `resolution_authority: "territorial_partition"`

### Pathway 3 — Creator Authority Resolution

If Pathways 1 and 2 fail to produce a clean resolution, the conflict is escalated to Creator Authority with:

- Full ConflictRecord
- Both directive envelopes
- Precedence analysis result and reason for failure
- Suspension clock status
- Recommended resolution (non-binding)

Creator issues a Resolution Instrument specifying which directive prevails, for which territories, for which duration. The Resolution Instrument is logged in the Override Log (A.17.4).

### Pathway 4 — Succession Logic Resolution

If Creator Authority does not respond within the suspension window, Succession Logic (A.7.4) activates. The Succession Authority issues the Resolution Instrument under the same constraints as Creator Authority. This pathway is the final backstop — it cannot fail silently.

---

## Endpoint Extensions to SGIL

```
POST   /api/sgil/conflicts                   Internal — log new ConflictRecord
GET    /api/sgil/conflicts/{id}              Retrieve conflict status and resolution pathway
POST   /api/sgil/conflicts/{id}/resolve      Creator/Succession Authority resolution submission
GET    /api/sgil/conflicts                   List all active conflicts (Creator/audit access only)
```

### POST /api/sgil/conflicts/{id}/resolve — Payload

```json
{
  "conflict_id": "uuid",
  "resolution_pathway": "automatic_precedence | territorial_partition | creator_resolution | succession_resolution",
  "prevailing_directive": "uuid",
  "suspended_directive": "uuid",
  "scope_partition": {
    "prevailing_territories": ["territory_a"],
    "suspended_territories": ["territory_b"],
    "partitioned_territories": ["territory_c"]
  },
  "resolution_instrument_id": "uuid",
  "resolved_by": "creator | succession_authority",
  "resolved_at": "ISO8601",
  "notes": "string"
}
```

---

## Kafka Topic Extensions

| Topic | Purpose |
|-------|---------|
| `sgil.conflicts.detected` | Published when ConflictRecord is created |
| `sgil.conflicts.suspended` | Published when Suspension Protocol activates |
| `sgil.conflicts.resolved` | Published when resolution pathway completes |
| `sgil.conflicts.escalated` | Published when Creator escalation triggers |
| `sgil.conflicts.succession` | Published when Succession Logic activates |

All conflict events feed into the SGIL Audit Stream (`sgil.audit_log`) with full payload, resolution pathway, and authority chain.

---

## PostgreSQL Schema Extensions

```sql
CREATE TABLE sgil.conflicts (
    conflict_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    directive_a         UUID NOT NULL REFERENCES sgil.directives(directive_id),
    directive_b         UUID NOT NULL REFERENCES sgil.directives(directive_id),
    conflict_type       TEXT NOT NULL,
    affected_territories JSONB NOT NULL,
    affected_layers     JSONB NOT NULL,
    detected_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status              TEXT NOT NULL DEFAULT 'detected',
    resolution_pathway  TEXT,
    resolution_authority TEXT,
    prevailing_directive UUID REFERENCES sgil.directives(directive_id),
    suspended_directive UUID REFERENCES sgil.directives(directive_id),
    resolution_instrument_id UUID,
    resolved_at         TIMESTAMPTZ,
    suspension_expires_at TIMESTAMPTZ NOT NULL,
    notes               TEXT,
    audit_hash          TEXT NOT NULL
);

-- Append-only constraint: no UPDATE or DELETE permitted
CREATE RULE no_update_conflicts AS ON UPDATE TO sgil.conflicts DO INSTEAD NOTHING;
CREATE RULE no_delete_conflicts AS ON DELETE TO sgil.conflicts DO INSTEAD NOTHING;
```

The `audit_hash` column stores the HMAC-SHA256 of the full row at insertion time, extending the existing audit chain to cover all conflict records.

---

## Immutability Constraints

The following constraints apply to CDAP and cannot be altered by any external party including government bodies:

- Conflict resolution cannot grant a government body Creator Authority
- The Suspension Protocol cannot be bypassed by either conflicting authority
- Automatic Precedence Resolution cannot be overridden by a lower-ranked authority claiming the resolution was incorrect
- A Resolution Instrument, once logged in the Override Log, is immutable
- Succession Logic cannot be prevented from activating when the suspension clock expires

---

## Consequences

### Positive

- Closes the E2/E3 conflict arbitration gap identified in ADR-SGIL-001 risks register
- Deterministic resolution logic — no ambiguity, no inference, fully auditable
- Suspension Protocol protects residents and operators from conflicting directives during arbitration
- Four-pathway resolution cascade ensures the System never enters a permanently unresolved state
- Full Kafka event stream + PostgreSQL audit chain maintains sovereign-grade traceability

### Risks and Open Items

| Risk | Severity | Mitigation |
|------|----------|------------|
| Three or more simultaneous conflicting directives (N-way conflict) not yet handled | Medium | CDAP v1 handles pairwise conflicts; N-way conflicts reduce to sequential pairwise resolution. ADR-SGIL-003 recommended for formal N-way treatment |
| Territorial partition (Pathway 2) requires territory boundary data to be pre-registered in the Territory Matrix | Medium | Territory Matrix must be populated before CDAP go-live in any licensed zone |
| Suspension clock expiry under E3 (10 min) may be too tight for Creator acknowledgement in some scenarios | High | Pre-establish a dedicated Creator emergency channel with guaranteed SLA; define Succession Authority activation criteria clearly in A.7.4 |
| Conflict Classifier determinism must be formally verified — edge cases in payload incompatibility detection | Medium | Require unit test suite covering all ConflictType classifications before production deployment |

---

## Related Documents

- ADR-SGIL-001 — Sovereign Government Interface Layer
- Annex A Volume One — A.7.4 Succession Logic
- Annex A Volume One — A.18.2 Fallback Protocols
- Annex A Volume One — A.17.4 Override Log
- Annex A Volume One — A.24.9.4 Creator Override Triggers
- **Pending:** ADR-SGIL-003 — N-Way Conflict Resolution (3+ simultaneous directives)

---

*This ADR is binding upon all licensees, operators, and administrators. It is a hard prerequisite for E2 and E3 emergency directive go-live. Creator Authority acknowledgement required before implementation.*

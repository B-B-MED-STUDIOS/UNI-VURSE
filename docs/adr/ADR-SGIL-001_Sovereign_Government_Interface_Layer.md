# ADR-SGIL-001: Sovereign Government Interface Layer

**Status:** Proposed  
**Deciders:** Creator Authority — BUILT BY M.E.D Studios  
**Date:** 2026-05-02  
**Document Reference:** Annex A Volume One, A.24 / A.24.9  

---

## Context

The System currently processes council-level directives through the Council Alignment tier (A.10.2) and internal operator flows through the EPIC Console API. No authenticated channel exists for sovereign government bodies — federal agencies, statutory authorities, and cross-jurisdictional legislative instruments — to interact with the System at an authority level above councils but below Creator Authority.

The existing RBAC/ABAC engine, HMAC-SHA256 audit chain, and JWT clearance claims (`clearance`, `jurisdiction`, `capabilities[]`) provide the technical substrate for a formally authenticated government interface. However, no API surface, directive envelope schema, or escalation pathway currently covers this tier.

SGIL fills this gap as a formally authenticated interface layer, not a governance layer. It is a bounded module within the existing platform — not a new service.

---

## Decision

Implement SGIL as a dedicated API surface within the existing FastAPI backend, backed by a separate PostgreSQL schema (`sgil`), with Kafka topic routing for directive events and full integration into the existing HMAC-SHA256 audit chain.

---

## Directive Envelope Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "SGILDirective",
  "type": "object",
  "required": [
    "directive_id",
    "issuing_authority",
    "classification",
    "scope",
    "digital_signature",
    "issued_at",
    "expires_at",
    "payload"
  ],
  "properties": {
    "directive_id": { "type": "string", "format": "uuid" },
    "issuing_authority": {
      "type": "object",
      "required": ["authority_id", "jurisdiction", "credential_token"],
      "properties": {
        "authority_id": { "type": "string" },
        "jurisdiction": { "type": "string", "enum": ["federal", "state", "statutory"] },
        "credential_token": { "type": "string", "description": "Jurisdiction-issued signed credential" }
      }
    },
    "classification": {
      "type": "string",
      "enum": ["legislative", "regulatory", "emergency", "advisory"]
    },
    "emergency_level": {
      "type": "string",
      "enum": ["E1", "E2", "E3"],
      "description": "Required when classification is emergency"
    },
    "scope": {
      "type": "object",
      "required": ["territories", "duration_hours", "affected_layers"],
      "properties": {
        "territories": { "type": "array", "items": { "type": "string" } },
        "duration_hours": { "type": "integer", "minimum": 1 },
        "affected_layers": {
          "type": "array",
          "items": {
            "type": "string",
            "enum": ["governance","policy","allocation","compliance","intelligence","operational","audit"]
          }
        }
      }
    },
    "digital_signature": { "type": "string", "description": "HMAC-SHA256 of envelope excluding this field" },
    "issued_at": { "type": "string", "format": "date-time" },
    "expires_at": { "type": "string", "format": "date-time" },
    "payload": { "type": "object", "description": "Directive-specific content" }
  }
}
```

---

## Pydantic Model

```python
from pydantic import BaseModel, UUID4
from typing import Literal, List, Optional
from datetime import datetime
from enum import Enum

class Jurisdiction(str, Enum):
    federal = "federal"
    state = "state"
    statutory = "statutory"

class DirectiveClassification(str, Enum):
    legislative = "legislative"
    regulatory = "regulatory"
    emergency = "emergency"
    advisory = "advisory"

class EmergencyLevel(str, Enum):
    E1 = "E1"
    E2 = "E2"
    E3 = "E3"

class AffectedLayer(str, Enum):
    governance = "governance"
    policy = "policy"
    allocation = "allocation"
    compliance = "compliance"
    intelligence = "intelligence"
    operational = "operational"
    audit = "audit"

class IssuingAuthority(BaseModel):
    authority_id: str
    jurisdiction: Jurisdiction
    credential_token: str

class DirectiveScope(BaseModel):
    territories: List[str]
    duration_hours: int
    affected_layers: List[AffectedLayer]

class SGILDirective(BaseModel):
    directive_id: UUID4
    issuing_authority: IssuingAuthority
    classification: DirectiveClassification
    emergency_level: Optional[EmergencyLevel] = None
    scope: DirectiveScope
    digital_signature: str
    issued_at: datetime
    expires_at: datetime
    payload: dict

class SGILRejection(BaseModel):
    directive_id: UUID4
    rejection_reason: str
    failed_check: Literal[
        "immutability", "territorial", "ethical_primacy",
        "compliance_compatibility", "authentication"
    ]
    rejected_at: datetime
    escalated_to_creator: bool

class SGILEscalation(BaseModel):
    directive_id: UUID4
    escalation_reason: str
    trigger_condition: str
    escalated_at: datetime
    creator_acknowledged: bool = False
    succession_logic_activated: bool = False
```

---

## Endpoint Group Contract

| Method | Route | Purpose |
|--------|-------|----------|
| POST | `/api/sgil/directives` | Submit directive for authentication + verification |
| GET | `/api/sgil/directives/{id}` | Retrieve directive status and routing outcome |
| POST | `/api/sgil/directives/{id}/ack` | Creator acknowledgement of escalated directive |
| POST | `/api/sgil/reject` | Internal — log rejection + notify issuing authority |
| POST | `/api/sgil/escalate` | Internal — trigger Creator escalation or Succession Logic |
| GET | `/api/sgil/audit` | SGIL Audit Stream (lawful government request only) |

### POST /api/sgil/directives

**Request Headers:**
```
X-SGIL-Credential: <jurisdiction-issued token>
X-SGIL-Signature: <HMAC-SHA256 of envelope>
Authorization: Bearer <JWT with clearance: sgil_submitter>
```

**Response Codes:**

| Code | Meaning |
|------|----------|
| 202 | Received — verification queued |
| 401 | Authentication failed |
| 422 | Schema invalid |
| 451 | Immutability conflict — quarantined |

### POST /api/sgil/escalate — Payload

```json
{
  "directive_id": "uuid",
  "trigger": "e3_sovereign_emergency | immutability_breach | conflicting_directives",
  "escalated_at": "ISO8601",
  "creator_response_deadline": "ISO8601",
  "succession_fallback": true
}
```

---

## Four-Check Verification Pipeline

| Check | Condition | Failure Action |
|-------|-----------|----------------|
| Immutability | Conflicts with Creator Authority, Succession Logic, Override Protocol, or Audit Ledger | Quarantine + Creator escalation |
| Territorial | Outside licensed territory scope | Reject |
| Ethical Primacy | Violates Zero-Displacement Mandate or A.4.3/A.4.6 | Escalate with conflict notation |
| Compliance Compatibility | Exceeds any layer's designated authority | Route through Override Protocol |

---

## Emergency Protocol — Level Classification

| Level | Trigger | Response Window | Immutability Bypass |
|-------|---------|-----------------|---------------------|
| E1 — Operational | Local safety event, infrastructure failure | 4 hours | None |
| E2 — Territorial | Multi-territory disruption, mass displacement | 1 hour | None |
| E3 — Sovereign | National emergency, declared state of crisis | Immediate | None — Creator escalation mandatory |

---

## Platform Layer Distribution

| SGIL Component | Platform Layer | Technology |
|----------------|---------------|-------------|
| Authentication + signature verification | FastAPI middleware | JWT + HMAC-SHA256 |
| Four-check verification pipeline | Policy Engine | Python service, async |
| Directive routing | Kafka topic: `sgil.directives` | Kafka + consumer groups |
| Rejection logging | PostgreSQL `sgil.rejections` | Append-only table |
| Escalation to Creator | Kafka topic: `sgil.escalations` + webhook | Kafka + HTTPS push |
| SGIL Audit Stream | PostgreSQL `sgil.audit_log` | Cryptographic chain, immutable |
| Emergency AAP | FastAPI route flag + Kafka priority queue | K8s priority class |
| Post-emergency reconciliation | Scheduled job | K8s CronJob, 72h post-closure |
| Succession Logic activation | Existing A.7.4 module | Event-driven trigger via Kafka |

---

## Consequences

### Positive

- Closes the authority gap between councils and Creator Authority with a fully auditable, tamper-resistant channel
- All existing audit infrastructure (HMAC-SHA256 chain, genesis hash) extends naturally — no new cryptographic primitives required
- No new services required; SGIL is a bounded module within the existing FastAPI/PostgreSQL/Kafka stack
- Immutability constraints enforced at the interface layer prevent legislative capture, regulatory overreach, or emergency misuse

### Risks and Open Items

| Risk | Severity | Mitigation |
|------|----------|------------|
| E3 Sovereign "Immediate" response requires pre-warmed circuit breaker bypass and K8s priority class config | High | Stress-test before production; define degraded-mode fallback |
| Government credential tokens are jurisdiction-specific — no federation registry yet defined | Medium | Scope per territory before SGIL go-live in any licensed zone |
| Simultaneous conflicting E2+ directives have no conflict arbitration protocol | High | ADR-SGIL-002 required before E2/E3 go-live |
| AAP deferred checks (6h window) create a compliance gap if emergency closes before checks complete | Medium | Automated CronJob trigger on emergency closure event |

---

## Related Documents

- Annex A Volume One — A.24 Sovereign Government Interface Layer
- Annex A Volume One — A.24.9 SGIL Emergency Protocol
- ADR-001 — Audit Chain Architecture
- A.7.4 — Succession Logic
- A.10.2 — Council Alignment Tier
- **Pending:** ADR-SGIL-002 — Conflicting Directive Arbitration Protocol

---

*This ADR is binding upon all licensees, operators, and administrators. It supersedes any prior informal interpretation of government-facing System authority. Creator Authority acknowledgement required before implementation.*

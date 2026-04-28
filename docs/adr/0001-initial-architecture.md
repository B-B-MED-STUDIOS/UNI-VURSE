# ADR‑0001: Initial Architecture and Technology Choices

## Status

Accepted

## Context

The EPIC.OS Codex Enforcement Agent is responsible for executing operational tasks under the governance of the EPIC.OS control plane. It must perform policy evaluation, idempotency checks, controlled tool invocation, audit logging and status reporting. The initial implementation makes a number of architectural choices that influence the direction of the project.

### Framework selection

We selected **FastAPI** as the web framework for the agent for the following reasons:

* **Asynchronous I/O**: FastAPI is built on top of Starlette and supports async endpoints, allowing non‑blocking execution and integration with external services without thread exhaustion.
* **OpenAPI generation**: FastAPI automatically generates an OpenAPI specification from Python type hints, which is critical for interoperating with the EPIC.OS orchestrator and for automated client generation.
* **Validation**: Pydantic models provide runtime validation of request and response schemas, reducing the likelihood of invalid task envelopes or audit records.

### Database

An in‑memory data structure is used in this initial version for idempotency and audit storage. We plan to migrate to a durable Postgres implementation with migrations defined in `/db/migrations`. This decision allows rapid iteration while maintaining a clear path toward production‑grade persistence.

### Policy evaluation

Policy decisions are currently stubbed in `app/policy.py` with a simple allowlist. This will be replaced by a remote call to the EPIC.OS Policy Engine, enforcing centralized governance. Stubbing the policy locally allows the agent to be exercised and tested without requiring external dependencies.

## Decision

* Use FastAPI and Pydantic for the service layer, providing type‑safe request handling and automatic OpenAPI documentation.
* Keep the agent stateless aside from short‑lived idempotency and audit caches. Persistent storage will be implemented in a relational database.
* Isolate policy logic and tool resolution into their own modules (`policy.py` and `tools.py`) to allow replacement with remote services.
* Use GitHub Actions for continuous integration, running linting and unit tests on every push and pull request.
* Adopt a standard security policy and code of conduct to set expectations for responsible disclosure and community behaviour.

## Consequences

* The agent can be run locally with minimal dependencies and start serving requests quickly.
* Developers can rely on a generated OpenAPI spec (`openapi.yaml`) for integration tests and client stubs.
* Contributions must adhere to the defined coding standards (enforced via flake8) and pass unit tests before being merged.
* Further ADRs will capture subsequent decisions such as database selection, audit ledger implementation, authentication mechanisms and tenant isolation strategies.

# Orchestration and product contracts

## Initial scaling scenario

```text
principal or Kaits policy requests more agent capacity
        |
        +--> ainfra plan/apply --> infrastructure result
        |
        +--> Aibox plan/apply on selected target --> environment result
                                                |
                                                +-- Processkit Feature
                                                +-- Airunner Feature
                                                        |
                                                        +--> registers with Kaits
```

Kaits may skip ainfra when it already has a suitable target. It may also ask
Aibox to use a managed-container adapter where capacity allocation and workload
creation are one atomic Aibox operation.

## Minimal cross-product fields

The first contract does not require a global identity envelope. Each product
owns its resource IDs and authenticates Kaits according to its own policy.
Kaits maintains the relationship between:

- orchestration and assignment IDs;
- ainfra operation, deployment, target, and result references when applicable;
- Aibox operation, environment, workload, and result references; and
- Airunner agent-instance and registration references when applicable.

- **KAITS-CONTRACT-001:** calls to ainfra and Aibox SHOULD carry an opaque
  Kaits correlation ID for evidence lookup and an idempotency key for retry
  safety.
- **KAITS-CONTRACT-002:** correlation IDs MUST NOT grant authority, select
  credentials, or replace product-owned resource identity.
- **KAITS-CONTRACT-003:** Kaits MUST authenticate and receive authorization at
  each product boundary; successful authorization at one boundary MUST NOT be
  forwarded as implicit authority at another.
- **KAITS-CONTRACT-004:** Kaits MUST accept versioned product results through
  compatibility adapters and retain their immutable identity or digest.

## Compensation, not distributed rollback

Kaits coordinates durable operations that can succeed or fail independently.
It records partial state and offers explicit next actions. Cleanup is a new
authorized product operation, not rollback of a global transaction.

- **KAITS-CONTRACT-010:** every orchestration step MUST expose pending,
  running, succeeded, failed, cancelled, ambiguous, and recovery-required
  states where applicable.
- **KAITS-CONTRACT-011:** retries MUST reuse or deliberately replace the prior
  idempotency key and MUST NOT silently duplicate infrastructure, boxes, or
  agent registrations.
- **KAITS-CONTRACT-012:** Kaits MUST retain product-specific error and evidence
  references rather than flattening failures into generic prose.

## Organization and work graphs

Kaits treats graph engineering as an orchestration discipline, not a database
selection. A relatively stable organization graph describes participating
agents, routers, human gates, owned domains, supervision, and permitted
handoffs. An ephemeral work graph describes assignments, dependencies,
parallel branches, joins, retries, fallbacks, escalation, cancellation, and
completion propagation for one bounded outcome.

- **KAITS-CONTRACT-020:** graph nodes MUST declare stable type, owning
  authority, accepted inputs and outputs, required capabilities, lifecycle,
  and failure boundary rather than relying on prompt prose alone.
- **KAITS-CONTRACT-021:** graph edges MUST declare permitted source and target
  types, handoff contract, carried state and evidence, authorization,
  cardinality, timeout, retry, fallback, cancellation, and failure-propagation
  semantics as applicable.
- **KAITS-CONTRACT-022:** organization-graph identity and policy MUST remain
  distinct from the work-graph execution records created for one outcome.
- **KAITS-CONTRACT-023:** dynamic work-graph expansion or removal MUST be
  attributable, bounded by policy and budget, and represented as durable
  orchestration events; model output alone MUST NOT gain scheduling authority.
- **KAITS-CONTRACT-024:** joins MUST define required and optional predecessors,
  partial-success behavior, evidence aggregation, timeout, and cancellation of
  work that is no longer needed.

## Agent2Agent communication edges

Kaits may use [Agent2Agent (A2A) 1.0][a2a] as a client when delegating to an
Airunner or another compatible agent. It may also authorize and observe a work
edge whose messages flow directly between two agents. A2A is the optional
communication protocol for that edge; Kaits remains the owner of scheduling,
budget, supervision, and work-graph policy.

- **KAITS-CONTRACT-030:** Kaits MUST keep its assignment identity and lifecycle
  distinct from A2A Task and context identities and the remote agent's own run
  identity, with explicit versioned correlation mappings.
- **KAITS-CONTRACT-031:** A2A Agent Cards MAY contribute discovery and
  compatibility claims but MUST NOT establish Kaits registration, presence,
  readiness, lease, ownership, budget, or assignment authority.
- **KAITS-CONTRACT-032:** Kaits MUST NOT require all peer messages to transit
  Kaits. A direct A2A edge MAY be used when both agents are authenticated and
  policy authorizes the source, target, capability, data scope, budget,
  concurrency, delegation depth, and evidence obligations.
- **KAITS-CONTRACT-033:** direct communication MUST emit or reconcile enough
  durable status and result evidence for Kaits to supervise the work graph;
  missing or conflicting peer status becomes explicit ambiguous or
  recovery-required state rather than assumed success.
- **KAITS-CONTRACT-034:** A2A task, message, and artifact semantics MUST NOT
  replace Kaits joins, retries, fallbacks, escalation, cancellation
  propagation, leases, or compensation contracts.
- **KAITS-CONTRACT-035:** Kaits SHOULD use an official conformant A2A client
  implementation and MUST preserve protocol-version and capability negotiation
  rather than depending on one Airunner-specific wire behavior.

[a2a]: https://a2a-protocol.org/v1.0.0/specification/

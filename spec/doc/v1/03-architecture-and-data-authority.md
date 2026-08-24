# Architecture and data authority

## Authority map

| Authority | Owner |
|---|---|
| Company and portfolio intent, organization participation, assignments, orchestration records | Kaits |
| Infrastructure deployment and infrastructure result | ainfra |
| Agent-box deployment and environment result | Aibox |
| Repository-local process memory and validated project entities | Processkit in the owning repository |
| Portable agent loop, runtime state, checkpoints, heartbeat, and agent-run result | Airunner or another harness |
| Git history and accepted repository changes | Owning repository and its review process |

- **KAITS-ARCH-001:** Kaits MUST integrate through public product contracts,
  not another product's database, cache, internal module, or generated files.
- **KAITS-ARCH-002:** Kaits MAY keep projections for portfolio views, but they
  MUST be rebuildable or reconcilable and MUST name their source authority and
  observed revision.
- **KAITS-ARCH-003:** Kaits MUST NOT require Processkit in every repository or
  Airunner in every agent box merely to represent an external participant.
- **KAITS-ARCH-004:** orchestration logic, UI, and adapters SHOULD remain
  separable so another interface can exercise the same application use cases.
- **KAITS-ARCH-005:** Kaits owns its organization and work graph semantics but
  MUST NOT infer ownership of ainfra, Aibox, Processkit, or Airunner resources
  merely because their results or participants appear as graph nodes.
- **KAITS-ARCH-006:** persistence selection follows accepted graph contracts
  and measured access patterns. This draft does not require a graph database;
  any projection or specialized index MUST retain source authority and
  generation metadata.
- **KAITS-ARCH-007:** A2A is an optional adapter at an agent communication
  edge, not Kaits' canonical organization, policy, identity, scheduling, or
  persistence model.

## Intentionally unresolved

This draft does not decide:

- the implementation language or framework for Kaits v1;
- whether the existing application is evolved or replaced;
- the canonical company/organization model;
- the assignment, scheduling, queue, message, or resource schemas;
- the external API or agent protocol;
- persistence technology, topology, or deployment modes; or
- whether Kaits itself exposes MCP, another protocol, or several adapters.

# Product boundary

## Purpose

Kaits lets a principal operate and supervise an AI-first organization or team.
It owns portfolio-level intent, organization and participation views,
cross-repository coordination, resource demand, assignments, schedules,
presence, and orchestration records.

- **KAITS-PROD-001:** Kaits MUST treat ainfra, Aibox, Processkit, and Airunner
  as independently usable products with independently versioned contracts.
- **KAITS-PROD-002:** Kaits MUST call ainfra directly when it needs
  independently usable infrastructure to be created or scaled.
- **KAITS-PROD-003:** Kaits MUST call Aibox directly when it needs an agent box
  deployed on a local, existing, managed-container, or ainfra-produced target.
- **KAITS-PROD-004:** an Aibox environment MAY contain Processkit, Airunner,
  both, or neither as standard Features or native image content.
- **KAITS-PROD-005:** Kaits determines that an agent is available only from an
  Airunner or harness registration/health contract, not merely because Aibox
  reports a running container.
- **KAITS-PROD-006:** Kaits MUST preserve participant-repository authority. A
  portfolio view, policy, or assignment does not grant implicit write authority
  over a product repository.

## Non-goals established so far

- **KAITS-NONGOAL-001:** Kaits is not an infrastructure provisioner.
- **KAITS-NONGOAL-002:** Kaits is not a container or development-environment
  manager.
- **KAITS-NONGOAL-003:** Kaits does not implement a portable model/tool loop,
  checkpoint engine, or harness runtime owned by Airunner.
- **KAITS-NONGOAL-004:** Kaits does not redefine Processkit's repository-local
  entity schemas, state machines, or canonical project memory.
- **KAITS-NONGOAL-005:** Kaits does not create a distributed transaction across
  repositories or product APIs.
- **KAITS-NONGOAL-006:** Kaits v1 is not yet specified as a universal
  organization ontology or generic workflow engine.

## Product result pattern

Kaits owns an orchestration result for the coordination it performs. That
result references immutable ainfra infrastructure results, Aibox environment
results, and Airunner registration or run results without copying or extending
their schemas.

- **KAITS-PROD-010:** Kaits MUST NOT append organization or agent state to an
  ainfra, Aibox, Processkit, or Airunner result artifact.
- **KAITS-PROD-011:** partial completion MUST remain explicit; Kaits MUST NOT
  report orchestration success when infrastructure or a box exists but the
  requested agent has not become available.


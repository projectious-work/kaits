# Security, evidence, and company standards

## Initial security posture

- **KAITS-SEC-001:** Kaits MUST use least-privilege, separately revocable
  credentials for ainfra, Aibox, Airunner, repositories, model providers, and
  other external systems.
- **KAITS-SEC-002:** secrets MUST be references in committed configuration and
  MUST NOT enter product results, orchestration evidence, logs, prompts, or
  user-visible diagnostics.
- **KAITS-SEC-003:** natural-language intent, agent confidence, or successful
  planning MUST NOT authorize infrastructure creation, workload deployment,
  destructive cleanup, spend, or privilege escalation.
- **KAITS-SEC-004:** resource, spend, concurrency, time, and permission limits
  MUST be explicit policy inputs before unattended scaling ships.
- **KAITS-SEC-005:** imported product output and agent messages are untrusted
  data. They MUST NOT become executable instructions or authorization policy.

## Evidence

Kaits produces a Kaits-owned orchestration result containing its request,
policy and approval references, stable product-result references, timestamps,
step outcomes, agent registration outcome, cleanup state, and limitations.

- **KAITS-EVIDENCE-001:** evidence MUST distinguish facts observed directly by
  Kaits from claims imported from another product.
- **KAITS-EVIDENCE-002:** an optional correlation ID aids lookup but MUST remain
  distinct from product resource IDs and authenticated principals.

## Applicable company baseline

The following company standards apply unless a later reviewed Kaits decision
documents a necessary deviation:

- Git branching and release promotion;
- application configuration;
- application output, logging, and evidence;
- application profiles where deployment profiles are introduced;
- compatibility and machine interfaces;
- security and software supply chain;
- software verification and release engineering;
- product roadmap and development evidence;
- spec-driven development;
- open-source documentation; and
- AI-agent accessibility and generative discovery.

- **KAITS-STD-001:** Kaits MUST use the company CLI/MCP output and error
  conventions for any interfaces it later adopts, deviating only for a
  documented product-specific reason.
- **KAITS-STD-002:** project-authored GitHub Actions remain prohibited; build,
  test, release, and publication procedures are documented and run from an
  authorized local environment.

Host-gated execution and human-controlled host phases become applicable only
if a future Kaits release requires host-only credentials or publication steps.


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


# AGENTS.md

## Purpose and scope

kaits is the application that lets a principal run and supervise an AI-agent
team. It owns the product UI, portfolio and organization state, and
cross-product orchestration. Keep changes focused on that product boundary.

- **airunner** owns the independently usable agent execution/runtime surface;
  Kaits may register, assign, and supervise Airunner instances but does not
  duplicate their portable loop, checkpoint, or heartbeat implementation.
- **processkit** owns reusable, provider-neutral process primitives and skills;
  kaits may consume them but does not define their canonical schemas or
  workflows.
- **aibox** owns the development environment and workspace tooling; do not put
  product behavior or product configuration in it.
- **ainfra** owns independently usable infrastructure provisioning and its
  result artifacts; Kaits coordinates it through public contracts.

The intentionally incomplete v1 discussion baseline lives under
`spec/doc/v1/`. Where older product documentation assumes that Kaits itself
implements the portable agent loop, treat that material as implementation
evidence pending explicit reconciliation with the v1 boundary.

## Working agreement

Read `context/work-instructions/GENERAL.md` and
`context/work-instructions/DEVELOPMENT.md` before substantive changes. Keep
Python changes typed, use `uv` for dependencies, and never commit credentials,
local databases, or generated build output. Do not add GitHub Actions: this
repository validates and releases through documented manual commands.

## Validation

Run the relevant checks before proposing a change:

```bash
uv lock --locked
uv run ruff check .
uv run ruff format --check .
uv run python -m pytest -m 'not e2e'
```

Run the E2E suite when a user-facing flow changes. See
[`docs/governance/portfolio-standards.md`](docs/governance/portfolio-standards.md)
for release, dependency, data, and asset-provenance requirements.

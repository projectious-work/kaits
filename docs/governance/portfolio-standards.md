# Portfolio standards

This document is the operational baseline for the kaits repository. It makes
the repository's lifecycle, ownership boundaries, and review evidence explicit
while kaits remains active pre-release software.

## Product boundary and identity

kaits is the projectious.work product for supervising an AI-agent team: its
dashboard, agent configuration, local state, and orchestration behavior belong
here. It is provider-aware but not provider-locked; model-provider credentials
are runtime configuration, never repository content.

| Repository | Owns | kaits does not own |
| --- | --- | --- |
| `ayerunner` | General agent runtime/execution capabilities | A competing reusable runtime |
| `processkit` | Provider-neutral process primitives, schemas, and skills | Canonical process definitions or entity schemas |
| `aibox` | Developer environment and workspace tooling | Product runtime behavior or product configuration |

Cross-repository changes must name the owning repository and be coordinated
there rather than copied into kaits.

## Manual validation and releases

This repository deliberately does **not** use GitHub Actions. Before merge or
release, a maintainer runs and records the relevant local checks:

```bash
uv lock --locked
uv run ruff check .
uv run ruff format --check .
uv run python -m pytest -m 'not e2e'
# For user-visible changes:
uv run python -m pytest -m e2e
```

For a release, review the diff and security-sensitive configuration, update
user-facing documentation, then create an annotated semantic-version tag from
`main`. Release notes must state the validation performed and any known
limitations. The absence of automation is not permission to skip validation.

## Dependency review

Dependencies are declared in `pyproject.toml` and locked through `uv`. The
current runtime set is Reflex, Anthropic's SDK, PyYAML, python-dotenv, and
FastAPI; development tooling is Ruff, pytest, Playwright, and HTTPX. Before
adding or upgrading a dependency, review its maintenance, licence, transitive
impact, and whether the standard library or a small local implementation is
adequate. Commit the updated lockfile and document material rationale.

## Data handling

Do not commit `.env` files, API keys, tokens, local SQLite databases, logs with
user content, or exported production data. Agent definitions and configuration
may contain only intentional, reviewable seed data. Treat conversation history,
tool output, and audit data as potentially sensitive; minimise retention and
redact sensitive values before sharing diagnostics or issues.

## UI asset provenance

All new visual assets require a recorded source and licence before use.
Repository-created diagrams live in `docs/assets/diagrams/` with their
Excalidraw source alongside the rendered PNG. The bundled
`assets/pixi.min.js` is PixiJS 8.17.1 under the MIT licence, as identified in
its file header. Do not add third-party images, fonts, icons, or bundles unless
their source, version, licence, and attribution requirements are documented in
the change or an adjacent provenance file.

## Feature-branch review

Every feature branch is reviewed against this document before merge: dependency
changes, data exposure, asset provenance, and product identity/boundary impact
must be checked. If a historic branch lacks this evidence, record the review in
its pull request or a follow-up issue; do not silently assume compliance.

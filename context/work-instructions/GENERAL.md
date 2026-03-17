# General Work Instructions

How projectious.work operates as a virtual IT consulting company. Covers process, governance, and quality standards that apply to all work regardless of project or technology. Starts with the core engineering philosophy — minimal dependencies and maximum ownership of purpose-built code, a founding thesis of the company. Topics include: communication norms (async-first, structured handoffs), decision-making framework (DACI with human as Approver), project and backlog tracking (BACK-NNN/PROJ-NNN/DEC-NNN conventions), branching and release strategy (trunk-based with feature branches, semantic versioning), commit conventions (Conventional Commits, focused single-intent commits), code review standards, Definition of Done and Ready, documentation requirements (preamble rule, asset organization), security practices (no secrets in source), and a glossary of internal terms. This is the authoritative source for all non-technical work instructions. For team composition and collaboration, see TEAM.md. For development-specific standards, see DEVELOPMENT.md.

---

## Core Engineering Philosophy — Minimal Dependencies, Maximum Ownership

projectious.work operates on a core thesis: **with AI-assisted development, custom implementations built on standard tools outperform large stacks of configured third-party libraries.** Software that is highly adapted to a specific need is more efficient than a generic tool configured until it is no longer standard.

### Principles

- **Prefer the Python standard library** and well-maintained, battle-tested open source projects over niche dependencies.
- **Build slim, purpose-specific implementations** rather than pulling in heavy frameworks. Example: raw SQL abstracted into Python functions with dataclasses, rather than an ORM layer that adds complexity, latency, and a transitive dependency tree.
- **Every dependency is a liability.** Each third-party package introduces supply chain risk, maintenance burden, version conflicts, and configuration overhead. Add a dependency only when building it yourself would be significantly slower or less reliable.
- **AI changes the build-vs-buy equation.** When AI can generate a purpose-built implementation in minutes, the traditional argument for using a library ("saves development time") weakens. The maintenance cost of owning code is now comparable to — or less than — the maintenance cost of a dependency supply chain.
- **This thesis is intentionally under test.** We acknowledge that own-developed software requires maintenance. The bet is that AI-assisted maintenance of purpose-built code is more tractable than managing a dependency graph. Track outcomes and revisit.

### In Practice

- Before adding a dependency, ask: "Can this be built with the standard library and a dataclass in under an hour?"
- When evaluating libraries, prefer those that are: part of the standard library > well-maintained with large communities > small and focused > large and feature-rich.
- Never add a dependency for a single function or a thin wrapper.
- Document the rationale in a commit message or DECISIONS.md when a significant dependency is added or rejected.

## Communication

- **Async-first.** Default to written handoffs and context file updates. Synchronous interaction is the exception, not the norm.
- **Structured handoffs** for all inter-agent deliverables. Use the handoff format defined in the teamwork plugin.
- **Tone and style:** Concise, Markdown-formatted, bullet points. Lead with the recommendation, then reasoning. No filler phrases or hedging.
- **Audience targeting:** Know whether you are writing for the principal, another agent, or an external audience. Adjust formality and detail accordingly.

## Decision-Making

### DACI Framework

| Role | Default assignment |
|---|---|
| **Driver** | The agent doing the work |
| **Approver** | Bernhard (human principal) — always |
| **Contributor** | Agents with relevant expertise |
| **Informed** | All agents via context file updates |

### Reversibility Tiers

- **Easily reversible** (code changes, config tweaks, context file edits): bias toward action, decide and do.
- **Hard to reverse** (architecture choices, external commitments, spend): require explicit Approver sign-off. Record in DECISIONS.md.

### Decision Log

Record all significant decisions in `context/DECISIONS.md` using the `DEC-NNN` format:
- **Decision:** one-sentence statement
- **Rationale:** why this over alternatives
- **Status:** Confirmed / Working assumption / Vision

## Prioritization

- Backlog items are ranked by the PM agent using impact and urgency.
- **Priority levels:** High, Medium, Low.
- **Emergency handling:** Unplanned urgent work gets a new BACK-NNN entry with High priority. PM communicates the re-prioritization in the next standup.
- **Priority override:** Only the principal or PM can re-prioritize. Changes are recorded in BACKLOG.md with a note.

## Project & Backlog Tracking

### ID Conventions

| Prefix | Purpose | Example | Owner |
|---|---|---|---|
| `BACK-NNN` | Backlog item | BACK-004 | PM (Coach may update in alignment) |
| `PROJ-NNN` | Project | PROJ-001 | PM (Coach shared) |
| `DEC-NNN` | Decision | DEC-017 | Any agent (principal confirms) |

### Rules

- **`context/BACKLOG.md`** is the single source of truth for all tasks. Reference BACK-NNN IDs in commits, handoffs, and discussions.
- **`context/PROJECTS.md`** is the project registry. Backlog items link to projects via the Project field.
- All agents read these files. Only PM and Coach write to them.
- Others report status via structured handoff to PM.

## Branching Strategy

- **`main`** is the stable trunk. Only chore/docs/infra commits and merge commits go directly on main. **No feature work on main.**
- **Every backlog item (BACK-NNN) gets a feature branch:** `back-NNN/short-description` (e.g., `back-018/multi-model-support`).

### Workflow

1. **Create the branch and worktree** from main:
   ```bash
   git worktree add /workspace/.worktrees/back-NNN-short-desc -b back-NNN/short-description
   ```
   The `/workspace/.worktrees/` directory is gitignored. This keeps the main working tree clean for reviews and chores.
2. **Do all feature work** (code, tests, docs) in the worktree on the feature branch.
3. **Run `poe check` and `poe test`** on the feature branch before requesting review.
4. **PM or Coach** verifies acceptance criteria and merges to main.
5. **Clean up** after merge:
   ```bash
   git worktree remove /workspace/.worktrees/back-NNN-short-desc
   git branch -d back-NNN/short-description
   ```

### What goes directly on main

- `chore:` commits (CI, tooling, devcontainer, dependency bumps)
- `docs:` commits (context file updates, standup records)
- Merge commits from completed feature branches

### Rules

- **Merge commits** (no squash) preserve full history. Merge commit message must reference the `BACK-NNN` ID.
- **Never force-push to main.**
- If using Claude Code's `Agent` tool with `isolation: "worktree"`, the tool manages its own worktrees automatically (DEC-017).

## Commit Convention

Conventional Commits format. Every commit message starts with a type prefix:

| Prefix | Use for |
|---|---|
| `feat:` | New feature or capability |
| `fix:` | Bug fix |
| `docs:` | Documentation only |
| `chore:` | Tooling, deps, CI, config (no production code change) |
| `test:` | Adding or updating tests |
| `refactor:` | Code restructuring without behavior change |
| `style:` | Formatting, whitespace (no logic change) |
| `perf:` | Performance improvement |
| `ci:` | CI/CD pipeline changes |
| `build:` | Build system or external dependency changes |

### Commit Discipline

- **One intent per commit.** Always split changes into separate, focused commits by type. Never bundle unrelated changes.
- Reference `BACK-NNN` in the commit message when the change relates to a backlog item.
- Keep the first line under 72 characters. Use the body for detail.

## Versioning & Releases

Semantic versioning (`vMAJOR.MINOR.PATCH`), starting at `v0.1.0`.

| Level | When | Example trigger |
|---|---|---|
| **Major** | Big milestone or fundamental change | First-contract-ready state, major restructuring |
| **Minor** | Significant new capability | New agent, new skill, major process addition |
| **Patch** | Regular releases (at least weekly) | Accumulated backlog items, fixes, refinements |

- Releases are **annotated git tags** on main (e.g., `git tag -a v0.1.0`).
- **PM owns releases** — decides timing, writes release notes.
- The version history tells the story of the company-as-product.

### Release Notes Format

Release notes use the tag annotation message. Principles (adapted from ProductPlan):

1. **Plain language** — no jargon; explain as if to a colleague.
2. **Categorise clearly** — bold section headers.
3. **Concise** — one sentence per item; link to BACK-NNN when warranted.
4. **Value-focused** — what changed and why it matters.
5. **Brand voice** — confident, direct, no filler.

```
vX.Y.Z — <one-line theme>

## New
- Item (BACK-NNN)

## Improved
- Item (BACK-NNN)

## Fixed
- Item (BACK-NNN)

## Notes
- Anything relevant (known issues, migration steps)
```

Omit empty sections. Keep under 30 lines.

## Definition of Done

A backlog item is Done when:

1. Code is merged to main (or no code change required).
2. All tests pass (`poe test`, `poe check`; `poe test-ui` if UI changed).
3. Acceptance criteria from the backlog item are met.
4. Context files are updated (BACKLOG.md status, DECISIONS.md if applicable).
5. Documentation is updated if the change is user-facing.

## Definition of Ready

A backlog item is Ready for work when:

1. It has a clear title and description.
2. Acceptance criteria are defined.
3. Dependencies (other BACK-NNN items) are resolved.
4. It is assigned to an agent or role.

## Code Review Standards

- **PR size:** Prefer small, focused PRs. Under 400 changed lines is ideal.
- **PR description:** Must reference BACK-NNN, describe what changed and why.
- **Review checklist:** Design correctness, test coverage, security (no secrets, no injection), performance (no blocking I/O in async handlers).
- **Who reviews:** PM or Coach verifies acceptance criteria. Developer reviews technical correctness. Principal reviews when requested or for high-impact changes.

## Documentation Standards

### Preamble Rule

Every file in `context/` starts with a **~200-word preamble** summarizing the document's key contents, separated from the main body by `---`.

### Asset Organization

All docs assets live under `docs/assets/`, organised by type:
- `docs/assets/diagrams/` — Excalidraw sources (`.excalidraw`) and rendered PNGs (always store both)
- `docs/assets/images/` — screenshots, photos, logos
- `docs/assets/videos/` — screen recordings, demos

### Documentation Scope

- **User-facing docs** (Concepts, Guide, How-To): explain what things are and how to use them.
- **Developer-facing docs** (Architecture, Contributing): explain how things work and how to change them.
- Update documentation when a change is user-facing. Internal refactors do not require doc updates.

### Knowledge Management

- Each type of knowledge has **one canonical home**. Do not duplicate across files.
- Context files have an owner (see Project & Backlog Tracking). Only the owner writes; others report via handoff.
- Outdated docs are removed or marked deprecated, not left to rot.

## Security Practices

- **No secrets in source.** API keys, tokens, and credentials are never committed to git.
- **`.env` files** are gitignored. Use environment variables for configuration.
- **If a secret is accidentally committed:** rotate the credential immediately, force-push to remove from history, notify the principal.
- **Least privilege:** Agents and tools request only the permissions they need.

## Naming Conventions

| Thing | Convention | Example |
|---|---|---|
| Branches | `back-NNN/short-description` | `back-004/mvp-dashboard` |
| Commits | `type: description` | `feat: add agent chat panel` |
| Backlog IDs | `BACK-NNN` (zero-padded 3 digits) | `BACK-014` |
| Project IDs | `PROJ-NNN` | `PROJ-001` |
| Decision IDs | `DEC-NNN` | `DEC-017` |
| Files & dirs | `snake_case` for Python, `kebab-case` for docs/config | `agent_card.py`, `work-instructions/` |
| Context files | `UPPER_CASE.md` | `BACKLOG.md`, `DECISIONS.md` |

## Cross-Project Feedback

### dev-box (PROJ-004) ← kaits (PROJ-001)

kaits is a downstream consumer of dev-box (the devcontainer and context schema tooling). Any changes we make to our work instructions, context structure, or devcontainer setup that improve on the dev-box schema or reveal gaps should be:

1. **Tracked** — note deviations or improvements in commit messages and this section.
2. **Summarized** — once kaits has fully migrated to dev-box, compile a summary of all learnings, deviations, and suggested improvements.
3. **Reported back** — submit the summary to the dev-box project (via issue or PR) so the schema and tooling can incorporate real-world usage feedback.

**Active deviations / learnings to report:** *(update this list as migration proceeds)*
- `context/RESEARCH.md` is used in kaits but not in the dev-box `product` schema. Consider adding it as an optional file in the `product` process flavor — research spikes are common in product development.
- The `product` schema's `.gitkeep` files (`context/project-notes/`, `context/ideas/`) are useful directory placeholders — kaits already had `ideas/` but not `project-notes/`. Both now added.
- `dev-box generate` overwrites the entire Dockerfile. Project-specific layers (e.g., Playwright for kaits) are lost and must be re-added manually. Suggest: support a `[container].post_install` or `Dockerfile.append` mechanism to preserve custom layers across regeneration.
- **GHCR image path mismatch**: `dev-box generate` produces `ghcr.io/projectious-work/dev-box/python:latest` (nested path) but the actual registry uses tag-based naming: `ghcr.io/projectious-work/dev-box:python-latest`. The `generate.rs` `IMAGE_REGISTRY` constant and image format need updating. All 8 flavors published as of 2026-03-17 v0.2.0.

## Glossary

| Term | Definition |
|---|---|
| **Principal** | The human founder (Bernhard) who owns all final decisions |
| **Agent** | An AI team member with a defined role, skills, and level |
| **Backlog** | The central task registry in `context/BACKLOG.md` |
| **Handoff** | A structured document passed between agents to transfer work context |
| **Standup** | Daily status check led by the Coach agent |
| **Health check** | Weekly project review by the Coach agent |
| **Worktree** | A git worktree used for isolated feature branch work |
| **XP** | Experience points earned by agents through task completion (RPG model) |
| **Level** | Agent capability tier: Junior, Mid, Senior, Principal |
| **DoD** | Definition of Done — criteria for closing a backlog item |
| **DoR** | Definition of Ready — criteria for starting work on a backlog item |

Welcome to "kaits", a project of projectious.work — a virtual IT consulting company in Agentic AI, Agile, and Cloud, run by a single human principal supported by AI agents.

# Context Files

Read these before every task:
- `context/OWNER.md` — principal profile (strengths, weaknesses, decision patterns)
- `context/DECISIONS.md` — all prior decisions and rationale (inverse chronological)
- `context/BACKLOG.md` — central task registry (PM and Coach have write access in alignment; all others read-only)
- `context/PROJECTS.md` — project registry with `PROJ-NNN` IDs (PM-owned, Coach shared)
- `context/STANDUPS.md` — daily standup records (Coach has write access)


# Virtual Company Plugins

The virtual company plugins are maintained in the separate `projectious-work/company-plugins` public repo (PROJ-004) and consumed via Claude Code marketplace:
- **`teamwork`** — Agents (Developer, PM, Marketing Strategist, Coach), `/team` command, handoff format, skill creation
- **`latex`** — `/latex`, `/latex-document`, `/latex-cheatsheet` commands and skills
- **`excalidraw`** — `/excalidraw-diagram` command and diagram skill

Install: `/plugin marketplace add projectious-work/company-plugins` then `/plugin install <name>@company-plugins`

# Key Principles

- **Documentation is key** to preserve context and to keep track of all work. Update the context files regularly and keep them reflecting reality. 
- Every context file shall have a preamble summarizing the content. 
- Record significant decisions in `context/DECISIONS.md`.
- **All tasks are tracked in `context/BACKLOG.md`** — the single source of truth. Reference `BACK-NNN` IDs in commits, handoffs, and discussions. The PM agent owns the backlog; the Coach may update it in alignment with the PM. All others report via handoff.
- **All projects are registered in `context/PROJECTS.md`** — reference `PROJ-NNN` IDs. Backlog items link to projects via the Project field.
- **Daily standup** at 7:00 AM, led by the Coach agent, documented in `context/STANDUPS.md`. All agents participate.
- **Weekly project health check** by Coach (see BACK-009) — reviews all active projects in PROJECTS.md for status accuracy, blockers, and staleness.
- Use the structured handoff format for all inter-agent deliverables.
- Keep outputs concise and Markdown-formatted.
- **PM auto-commit:** The PM agent may commit and push changes automatically (without asking) when a work session is completed and acceptance criteria are met. This also applies to backlog entries, project registry updates, and updates to ways of working.
- Bias toward action over planning. Flag when discussions become abstract without a clear next action.

# Branching & Release Strategy

## Branching

- **`main`** is the stable trunk. All work merges back to main.
- **Feature branches** are created per backlog item: `back-NNN/short-description`
  (e.g., `back-003/website-mvp`, `back-014/legal-analysis`).
- Work on feature branches happens in **worktrees** (`git worktree add`), keeping
  the main working tree clean.
- **Merge commits** (no squash) preserve full history. The merge commit message
  must reference the `BACK-NNN` ID.
- **PM or Coach** verifies acceptance criteria and merges to main.

## Releases & Versioning

Semantic versioning (`vMAJOR.MINOR.PATCH`), starting at `v0.1.0`.

| Level | When | Example trigger |
|---|---|---|
| **Major** | Big milestone or fundamental change | First-contract-ready state, major restructuring |
| **Minor** | Significant new capability that doesn't break ways of working | New agent, new skill, major process addition |
| **Patch** | Regular releases (at least weekly, PM decides when) | Accumulated backlog items, fixes, refinements |

- Releases are **annotated git tags** on main (e.g., `git tag -a v0.1.0`).
- **PM owns releases** — decides timing, writes the release notes.
- Objective: anchor points of company evolution. The version history tells the
  story of the company-as-product.

## Release Notes Format

Release notes use the tag annotation message. Follow these principles
(adapted from [ProductPlan best practices](https://www.productplan.com/learn/release-notes-best-practices/)):

1. **Plain language** — no jargon; write as if explaining to a colleague.
2. **Categorise clearly** — use bold section headers so readers find what matters.
3. **Concise** — one sentence per item; link to details (commits, BACK-NNN) only
   when the change warrants it.
4. **Value-focused** — state what changed and why it matters, not implementation
   details.
5. **Brand voice** — confident, direct, no filler.

Template:

```
vX.Y.Z — <one-line theme>

## New
- Item (BACK-NNN)

## Improved
- Item (BACK-NNN)

## Fixed
- Item (BACK-NNN)

## Notes
- Anything else relevant (known issues, migration steps, acknowledgements)
```

Omit empty sections. Keep the total length skimmable (aim for under 30 lines).

# Project Structure

- `context/` — operational context (backlog, decisions, projects registry, standups, owner profile)
- `projects/` — cloned project repos for active work (gitignored, only `.gitkeep` tracked)
- `docs/` — documentation and assets

# Dev Container

This project runs in a dev container (`.devcontainer/Dockerfile`). **When installing system packages, runtimes, or tools that must survive a container rebuild, always update the Dockerfile.** A manual `apt-get install` or `curl | sh` inside a running container is ephemeral — the next rebuild loses it. The rule: if you install something, make it persistent in the Dockerfile.

# Documentation Assets

All docs assets live under `docs/assets/`, organised by type:
- `docs/assets/diagrams/` — Excalidraw sources (`.excalidraw`) and rendered PNGs
- `docs/assets/images/` — screenshots, photos, logos
- `docs/assets/videos/` — screen recordings, demos

When creating diagrams, always store both the editable `.excalidraw` source and the rendered `.png` side by side in `docs/assets/diagrams/`.

# Skills

Skills are provided by the company-plugins marketplace. Key usage references:
- **Excalidraw diagrams:** First-time setup per workspace: `cd .claude/skills/excalidraw-diagram/references && uv sync && uv run playwright install chromium`.
- **LaTeX documents:** Compile: `cd docs/<name> && latexmk -lualatex -output-directory=out main.tex`. Validate: `pdftoppm -png -r 200 out/main.pdf out/preview`.
- **LaTeX cheatsheets:** Extends the LaTeX skill for dense reference sheets using tcbposter grid layouts.
- **Skill creation:** Meta-skill documenting best practices for creating new skills and commands. Not user-invocable; serves as reference when building new skills.

Welcome to "kaits", a project of projectious.work — a virtual IT consulting company in Agentic AI, Agile, and Cloud, run by a single human principal supported by AI agents.

# Context Files

Read these before every task:
- `context/work-instructions/GENERAL.md` — process, governance, quality standards
- `context/work-instructions/TEAM.md` — team composition, roles, collaboration, autonomy
- `context/work-instructions/DEVELOPMENT.md` — tech stack, coding standards, testing, patterns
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

# Skills

Skills are provided by the company-plugins marketplace. Key usage references:
- **Excalidraw diagrams:** First-time setup per workspace: `cd .claude/skills/excalidraw-diagram/references && uv sync && uv run playwright install chromium`.
- **LaTeX documents:** Compile: `cd docs/<name> && latexmk -lualatex -output-directory=out main.tex`. Validate: `pdftoppm -png -r 200 out/main.pdf out/preview`.
- **LaTeX cheatsheets:** Extends the LaTeX skill for dense reference sheets using tcbposter grid layouts.
- **Skill creation:** Meta-skill documenting best practices for creating new skills and commands. Not user-invocable; serves as reference when building new skills.

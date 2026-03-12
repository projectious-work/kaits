# Backlog

Single source of truth for all tasks across all projects at projectious.work. Each task has a unique BACK-NNN identifier referenced in commits, handoffs, and discussions. The PM agent owns this file and is responsible for task intake, structuring, prioritization, and status updates. The Coach agent may update in alignment with the PM. All other agents report their progress via structured handoffs — they do not write to this file directly. Status values: Todo, In Progress, Done, Blocked. Priority values: High, Medium, Low. Every task links to a project via PROJ-NNN. See `work-instructions/GENERAL.md` for the full Definition of Done and Definition of Ready.

---

| ID | Title | Status | Assignee | Project | Priority | Created |
|---|---|---|---|---|---|---|
| BACK-001 | kaits: Discovery phase — define vision, research, draft PRD | Done | PM | PROJ-001 | High | 2026-03-10 |
| BACK-002 | kaits: Research similar AI orchestrator projects | Done | Researcher | PROJ-001 | High | 2026-03-10 |
| BACK-003 | kaits: Draft comprehensive PRD | Done | PM | PROJ-001 | High | 2026-03-10 |
| BACK-004 | kaits: MVP — Reflex dashboard with 3 agents + chat | Done | Developer | PROJ-001 | High | 2026-03-10 |
| BACK-005 | kaits: README.md for repository | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-006 | kaits: MkDocs documentation scaffold + mkdocs.yml | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-007 | kaits: Docs — Home page | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-008 | kaits: Docs — Quick Start (install, first chat, config) | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-009 | kaits: Docs — Concepts (agents, skills, leveling, tasks, autonomy, memory, handoffs) | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-010 | kaits: Docs — Guide (YAML defs, dashboard, chat, model config) | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-011 | kaits: Docs — How-To (add agent, customize prompts, change provider, Docker) | Done | Developer | PROJ-001 | Low | 2026-03-10 |
| BACK-012 | kaits: Docs — Reference (YAML schema, rxconfig, env vars) | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-013 | kaits: Docs — Roadmap (phases 0-4 from PRD) | Done | Developer | PROJ-001 | Low | 2026-03-10 |
| BACK-014 | kaits: Docs — Contributing (how-to, dev setup, code of conduct) | Done | Developer | PROJ-001 | Low | 2026-03-10 |
| BACK-015 | kaits: Docs — Architecture (project structure, state mgmt, agent execution, decisions) | Done | Developer | PROJ-001 | Medium | 2026-03-10 |
| BACK-016 | Consolidate work instructions into context/work-instructions/ | Done | PM | PROJ-001 | High | 2026-03-12 |
| BACK-017 | kaits: Conversation persistence (SQLite) | Done | Developer | PROJ-001 | High | 2026-03-12 |
| BACK-018 | kaits: Multi-model support (OpenAI, OpenAI-compatible) | Todo | Developer | PROJ-001 | High | 2026-03-12 |
| BACK-019 | kaits: YAML agent editor in dashboard | Todo | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-020 | kaits: Autonomy boundary enforcement (supervised/guided/autonomous) | Todo | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-021 | kaits: Task model and PM agent intake | Todo | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-022 | kaits: Hierarchical task tree (parent/child decomposition) | Todo | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-023 | kaits: Agent-to-agent handoff (structured format) | Todo | Developer | PROJ-001 | Medium | 2026-03-12 |

## Notes

- BACK-001 through BACK-003 completed — discovery, research, and PRD done.
- BACK-004 complete — scaffold, tests, avatar fix, streaming verified with Haiku.
- BACK-005 and BACK-006 completed as part of the MVP scaffold (commit 94f0679).
- BACK-007 through BACK-015 completed — docs content was drafted during scaffold, reviewed and corrected for accuracy 2026-03-12.
- BACK-016 completed — work instructions consolidated into GENERAL.md, TEAM.md, DEVELOPMENT.md.
- BACK-017 through BACK-023 are Phase 1 items (Multi-Agent Foundation).
- Priority order: BACK-017 (persistence) → BACK-018 (multi-model) → BACK-019 (YAML editor) → BACK-020 (autonomy) → BACK-021/022 (tasks) → BACK-023 (handoffs).
- BACK-017 is the most critical UX gap — conversations are currently lost on restart.

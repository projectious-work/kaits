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
| BACK-018 | kaits: Multi-model support (OpenAI, OpenAI-compatible) | Done | Developer | PROJ-001 | High | 2026-03-12 |
| BACK-019 | kaits: Agent character creator — guided creation with RPG progression + free-text personality (DEC-019) | Done | Developer | PROJ-001 | High | 2026-03-12 |
| BACK-020 | kaits: Autonomy boundary enforcement (supervised/guided/autonomous) | Done | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-021 | kaits: Task model and PM agent intake | Done | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-022 | kaits: Hierarchical task tree (parent/child decomposition) | Done | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-023 | kaits: Agent-to-agent handoff (structured format) | Todo | Developer | PROJ-001 | Medium | 2026-03-12 |
| BACK-024 | kaits: Agent data model — DB-authoritative state with YAML export/import + validation (DEC-019) | Done | Developer | PROJ-001 | High | 2026-03-13 |
| BACK-025 | kaits: XP/leveling engine — progression curves, stat gating, milestone promotions (DEC-019) | Done | Developer | PROJ-001 | Medium | 2026-03-13 |
| BACK-026 | kaits: Skill tree visualization — role-based trees with unlock/lock states (DEC-019) | Todo | Developer | PROJ-001 | Medium | 2026-03-13 |
| BACK-027 | kaits: Company simulation design spike — departments, process templates, org chart (DEC-020) | Todo | Researcher | PROJ-001 | Low | 2026-03-13 |
| BACK-028 | kaits: Voice interaction — speech input and spoken output with agents (DEC-021) | Done | Developer | PROJ-001 | High | 2026-03-13 |
| BACK-029 | kaits: Frontend polish — fix inconsistencies, surface missing state (DEC-022, Phase A) | Done | Developer | PROJ-001 | High | 2026-03-13 |
| BACK-030 | kaits: MkDocs documentation update — architecture, new features, outdated pages | Done | Developer | PROJ-001 | High | 2026-03-13 |
| BACK-031 | kaits: Live environment testing — verify all features end-to-end in running app | Done | Developer | PROJ-001 | High | 2026-03-13 |
| BACK-032 | kaits: RPG UI elements — level-tiered cards, character sheet, party status (DEC-022, Phase B) | Done | Developer | PROJ-001 | Medium | 2026-03-13 |
| BACK-033 | kaits: Voice UX improvements — centered orb, waveform, responsive agent switcher (DEC-022, Phase C) | Done | Developer | PROJ-001 | Medium | 2026-03-13 |
| BACK-034 | kaits: .env loading + provider key validation (DEC-023) | Done | Developer | PROJ-001 | High | 2026-03-14 |
| BACK-035 | kaits: Centralized configuration module — Settings dataclass (DEC-023) | Done | Developer | PROJ-001 | Medium | 2026-03-14 |
| BACK-036 | kaits: Structured logging setup — dictConfig, JSON file handler, verbosity (DEC-023) | Done | Developer | PROJ-001 | Medium | 2026-03-14 |
| BACK-037 | kaits: Edit existing agents — reuse character creator wizard in edit mode | Done | Developer | PROJ-001 | High | 2026-03-15 |
| BACK-038 | kaits: Task overview UI — dashboard page showing all tasks with status, agent, priority | Done | Developer | PROJ-001 | Medium | 2026-03-16 |
| BACK-039 | kaits: Human input notifications — indicator when agents need approval (autonomy gating) | Todo | Developer | PROJ-001 | Medium | 2026-03-16 |
| BACK-040 | kaits: Research spike — heartbeat-driven agent loops, current state of art (OpenClaw, Claude Agent SDK, Letta, A2A, persistent agent patterns) | Done | Researcher | PROJ-001 | High | 2026-03-17 |
| BACK-041 | kaits: Research spike — always-on companion agent, multi-channel access (Telegram, voice daemon, webhooks), background team orchestration | Done | Researcher | PROJ-001 | High | 2026-03-17 |
| BACK-042 | kaits: Agent execution engine — heartbeat loop architecture (tick interval, checkpoint/replay, event stream, pause/resume) (depends: BACK-040) | Todo | Developer | PROJ-001 | High | 2026-03-17 |
| BACK-043 | kaits: Key agent architecture — always-on personal assistant daemon, multi-channel router, background team management (depends: BACK-041) | Todo | Developer | PROJ-001 | High | 2026-03-17 |
| BACK-044 | kaits: Task-centered UI redesign — task description/assignment as primary flow, personal assistant as entry point (DEC-024) | Todo | Developer | PROJ-001 | High | 2026-03-17 |
| BACK-045 | kaits: dev-box migration — replace hand-maintained .devcontainer/ with dev-box.toml + generated files | Blocked | Developer | PROJ-001 | Medium | 2026-03-17 |

## Notes

- BACK-001 through BACK-003 completed — discovery, research, and PRD done.
- BACK-004 complete — scaffold, tests, avatar fix, streaming verified with Haiku.
- BACK-005 and BACK-006 completed as part of the MVP scaffold (commit 94f0679).
- BACK-007 through BACK-015 completed — docs content was drafted during scaffold, reviewed and corrected for accuracy 2026-03-12.
- BACK-016 completed — work instructions consolidated into GENERAL.md, TEAM.md, DEVELOPMENT.md.
- BACK-017 completed — SQLite persistence with write-through cache (DEC-018).
- BACK-018 completed 2026-03-13 — provider abstraction with Anthropic (SDK) + OpenAI-compatible (httpx SSE) support, 17 provider tests.
- BACK-019 completed 2026-03-13 — Guided character creator wizard (Identity → Personality → Configuration → Review). Free-text personality fields (traits, dispositions, guidelines). New Agent button in sidebar. 20 new tests.
- BACK-024 completed 2026-03-13 — DB-authoritative agent model with agents table, CRUD, YAML seed/export/import, validation, personality fields (traits, dispositions, guidelines). Consolidated ChatState lazy-init into on_load. 20 new tests.
- BACK-025 completed 2026-03-13 — XP/leveling engine with progression curves (junior=0, mid=100, senior=500, principal=2000), auto-promotion, stat gating (tools, autonomy, models, context), XP awarded on message completion. 30 new tests.
- BACK-026 extends the RPG system (DEC-015, DEC-019): skill tree visualization.
- BACK-027 is a Phase 3+ design spike for the company simulation vision (DEC-020). Low priority — informing architecture, not blocking current work.
- BACK-028 completed 2026-03-13 — Browser-based voice interaction via Web Speech API. Mic button (STT) in chat input, voice toggle (TTS) in chat header. Client-side only, no new Python deps. 5 new tests.
- BACK-029 completed 2026-03-15 — XP progress bar in agent cards, dynamic status (active/idle), personality display (traits in card + full breakdown in chat header), promotion toast, gate enforcement warnings in creator review, system prompt in review step, consistent sizing (size="3" on all selects/textareas), voice toggle size="3", aria labels on icon buttons. 14 new tests.
- BACK-029 scope (DEC-022 Phase A): XP progress bar in agent cards, dynamic agent status (active/idle), personality display (traits/dispositions/guidelines), promotion toast, gate enforcement in creator, fix select/textarea sizing, voice toggle size="3", system prompt in review step, aria labels on icon buttons. Low effort — wiring existing state to components.
- BACK-030 scope: Update 5 outdated pages (model-configuration, change-provider, agent-schema, agent-definitions, concepts/agents). Create 7 new pages (character creator guide, progression system, voice interaction, agent data model/persistence, database schema, frontend architecture, API/state reference).
- BACK-031 scope: Manual verification of all features in running Reflex app — chat, voice, agent switching, character creator, XP awarding, promotion, DB persistence.
- BACK-032 scope (DEC-022 Phase B): Level-gated card borders/glow (green/blue/purple/gold), character sheet sidebar cards with stat summary, avatar XP ring, mission-style chat header, collapsible sidebar, party status bar. Enterprise-friendly styling — professional enough for corporate stakeholders.
- BACK-033 scope (DEC-022 Phase C): Centered voice orb, pulsing/waveform animation, TTS visualizer, responsive layout (mobile single-column with horizontal agent pills), quick-create single-screen option.
- BACK-034 scope (DEC-023): Add `python-dotenv` dependency, load `.env` at app startup, validate API keys early with clear error messages. Fix the immediate pain point of empty/invalid API keys producing cryptic SDK errors.
- BACK-035 scope (DEC-023): Create `kaits/config.py` with a `Settings` dataclass. Centralize defaults (DB path, default model, app name, log level). Layer: defaults → `.env` → env vars. Replace scattered `os.environ.get()` and hardcoded defaults.
- BACK-036 scope (DEC-023): Initialize logging via `logging.config.dictConfig` at app startup. Console handler (human-readable), rotating JSON file handler (`logs/kaits.jsonl`, 1MB, 3 backups). Custom `JSONFormatter`. Verbosity driven by `LOG_LEVEL` env var. Add structured context (agent name, model) to LLM-related log calls.
- BACK-038 scope: Task overview page or panel in the dashboard. Table/board view showing all tasks with columns: title, status (todo/in-progress/done/blocked), assigned agent, priority, parent task. Filter by agent, status. Depends on BACK-021 (task model).
- BACK-039 scope: When an agent in supervised/guided mode needs human approval, surface a notification or indicator in the UI. Badge on agent card, toast, or dedicated "needs attention" section. Depends on BACK-020 (autonomy enforcement).
- BACK-040 scope: Research spike — survey current state of heartbeat-driven agent environments (March 2026). Cover: OpenClaw (verify status, current API), Claude Agent SDK agent loops, Letta Server persistent agents, Google A2A protocol, Anthropic/OpenAI agent primitives, Devin/Cursor/OpenHands persistent agent patterns, Temporal/Prefect as execution backbones. Deliverable: updated RESEARCH.md section with architecture patterns and recommendations for kaits.
- BACK-041 scope: Research spike — always-on companion agent patterns. Cover: multi-channel access (Telegram bots + LLM, Discord, WhatsApp), voice daemon architectures, webhook-driven agent activation, background team orchestration patterns, "AI companion" architectures (Character.ai, Replika). Deliverable: updated RESEARCH.md section with patterns and recommendations.
- BACK-042 scope: Design decision + implementation — agent execution engine with heartbeat loop. Tick-based evaluation cycle (Perceive → Plan → Act → Observe), configurable tick interval as autonomy knob, checkpoint/replay for state persistence, event stream for audit trail, pause/resume for human-in-the-loop. Must be provider-agnostic (DEC-025). Depends on BACK-040 research.
- BACK-043 scope: Design decision + implementation — always-on personal assistant daemon. Multi-channel router (web chat, Telegram, voice), background agent team management, task intake and delegation, persistent state across channels. The user's primary interface into the virtual organization (DEC-024). Depends on BACK-041 research.
- BACK-044 scope: Frontend redesign — task-centered UX (DEC-024). Dashboard home shows tasks/projects instead of agent cards. Task creation → agent/team/department assignment flow. Personal assistant as primary entry point. Chat embedded in task context. Depends on BACK-042, BACK-043 for backend.
- BACK-045 scope: Replace hand-maintained .devcontainer/ (Dockerfile, docker-compose.yml, devcontainer.json) with dev-box.toml configuration. Use `python` image from ghcr.io/projectious-work/dev-box. Add Playwright as postCreateCommand. Validate container builds and all tools work.
- Priority order (updated 2026-03-17, DEC-024/025): BACK-040 (heartbeat research) → BACK-041 (always-on agent research) → BACK-042 (heartbeat engine) → BACK-043 (key agent architecture) → BACK-044 (task-centered UI) → BACK-039 (human input notifications) → BACK-023 (handoffs) → BACK-026 (skill tree viz) → BACK-027 (company sim spike) → BACK-045 (dev-box migration).

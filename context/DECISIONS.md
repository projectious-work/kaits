# Decisions Log

All significant decisions and their rationale, inverse chronological order.

---

## DEC-031 — kaits: Competitive positioning — enterprise agent governance layer (2026-03-21)

**Context:** Four-stream competitive landscape research (BACK-080) analyzed: Claude Skills ecosystem maturing into an open standard, vibe-coding platform convergence (Replit, Google Antigravity, Lovable), AIUC-1 as the first AI agent security standard, and OpenAI Super App convergence. Research at `context/research/competitive-landscape-2026-03.md`.

**Decision:** kaits positions as an **enterprise agent governance and orchestration layer**, not a vibe-coding tool. Strategic priorities:

1. **Adopt the Agent Skills open standard (SKILL.md)** in company-plugins for cross-tool portability. File dev-box issues for container-level skill support.
2. **Skill creation as RPG gameplay mechanic** — agents learn/create skills, evals feed XP system. Unique retention loop no competitor has.
3. **Agent team templates** — pre-configured teams for fast onboarding, inspired by Lovable/Replit templates but for agent teams, not apps.
4. **AIUC-1 compliance** — close the ~40% gap in kaits' existing governance stack. No competitor in the agent orchestration space advertises AIUC-1 alignment. Anthropic is a consortium member; expect the Claude ecosystem to eventually reward compliance.
5. **Marketplace safety** (prio 2) — supply chain security for external skills/agents with trust levels.
6. **File-to-agent** (prio 2) — process document → configured agent, inspired by Lovable's file-to-app.

**Key insight:** The market segments into enterprise agent governance (kaits), developer augmentation (Claude Code, Cursor), vibe coding (Replit, Lovable, Antigravity), and super-app convergence (OpenAI). kaits is meta to these — it orchestrates agents that could use any of them.

**Rationale:** Vibe coding is commoditizing rapidly. Enterprise governance (sandbox, audit, autonomy, AIUC-1) is kaits' defensible moat. The RPG/gamification layer is entirely unique. The Agent Skills open standard provides ecosystem alignment without vendor lock-in.

**kaits↔dev-box boundary:** dev-box = workbench (scaffolding + conventions), kaits = company OS (execution engine + governance + simulation). dev-box owns *structure* (context schema, container setup, `--process` scaffolding). kaits owns *execution* (who runs processes, enforcement, metrics, departments). Process documents in `context/processes/` are the bridge: dev-box scaffolds, kaits agents execute. SKILL.md spec is the shared contract for skills. dev-box v0.4.0 already solves content ownership: migration-prompt.md (never overwrites content), `dev-box backup`, `dev-box env` (named environments), `context/shared/` (cross-environment persistence). Standalone dev-box works without kaits at any `--process` level. Full analysis in BACK-084 and `context/research/competitive-landscape-2026-03.md` §4.4.

**Status:** Confirmed by principal.

---

## DEC-030 — kaits: UI tech stack — Reflex + PixiJS hybrid (2026-03-20)

**Context:** The dashboard redesign (BACK-060) revealed that Reflex's SVG-based floor plan lacked the game-like feel needed for the company simulation vision. The principal wanted a Cities:Skylines / Stellaris-style UI with a full-screen office viewport and overlay panels.

**Options evaluated (4 prototypes built):**
1. Dioxus (Rust → WASM/webview): SVG viewport, webview on desktop — not truly native
2. egui + eframe (Rust → wgpu): Native GPU rendering — poor text quality
3. PixiJS + React (JS → WebGL): Best visuals, browser text quality, Stellaris aesthetic
4. Reflex + PixiJS (Python + JS hybrid): Keeps existing Python stack + WebGL viewport

**Decision:** Reflex + PixiJS hybrid.

**Rationale:**
- Preserves existing 789 Python tests and all backend modules
- PixiJS provides WebGL game viewport (60fps, hardware-accelerated)
- Browser renders text (crisp, subpixel anti-aliased — solves egui's weakness)
- Stellaris-style glass-morphism overlays via CSS backdrop-blur
- Smallest migration effort — add canvas component to existing app
- MIT licensed throughout
- Future: API layer (BACK-070) enables decoupled frontends (Dioxus/native) later

**Channel strategy (related):** Own interface (PWA) over Telegram. LiveKit for voice. Telegram deprioritized to supplementary.

**What this supersedes:** DEC-001 (original Reflex choice) is extended, not replaced. Reflex remains the backend framework; PixiJS is added for the game viewport only.

---

## DEC-029 — kaits: Settings page as the single configuration entry point (2026-03-19)

**Decision:** All runtime configuration for kaits (company profile, model defaults, token prices, budget caps, API keys, logging) is managed through a dedicated Settings page (`/settings`). There is no separate admin panel, no config file editing in the UI, and no scattered configuration across pages.

**Rationale:** As the number of configurable concerns grew (BACK-056 company profile, BACK-061 budget caps, BACK-066 settings), it became clear that a single settings page provides a better UX than scattered inline configuration. The settings page reads from and writes to the same underlying sources (`company.yaml`, in-memory `Settings` singleton, `budget_caps` table), keeping the single source of truth intact. Company profile changes are written to `company.yaml` for persistence; model/logging changes update the `Settings` singleton in memory (require `.env` for permanent storage).

**Status:** Confirmed by principal.

---

## DEC-028 — kaits: Budget tracking via event log payload — no separate cost table (2026-03-18)

**Decision:** Token cost data (input tokens, output tokens, USD cost) is stored as JSON fields inside the `event_log.payload` column for `llm_response` events. Aggregation queries use SQLite `json_extract`. No separate `costs` or `token_usage` table is created.

**Rationale:** Storing cost in event payloads keeps all LLM interaction data in one place — the event log is already the source of truth for what happened and when. Adding a separate table would require a join for every cost query and introduce a synchronization risk. SQLite `json_extract` is performant for the query patterns needed (sum by agent, sum by period, daily trend). The tradeoff is that cost queries are slightly more verbose, but this is a reasonable trade for architectural simplicity.

**Status:** Confirmed by principal.

---

## DEC-027 — kaits: Dashboard-first redesign with toggleable views (2026-03-18)

**Decision:** The kaits home page (`/`) is a dashboard showing the state of the virtual company, not a chat interface. The chat interface moves to `/chat`. The dashboard provides: (1) a KPI row with real-time metrics (agent count, active tasks, done today, needs review, system health); (2) a toggleable main view — Task Flow (kanban pipeline) or Office View (SVG virtual floor plan); (3) an activity feed from the event log; (4) a right sidebar with heartbeat status and budget summary.

**Rationale:** Principal feedback (DEC-024) established that the product vision is managing a virtual organization, not chatting with individual agents. The dashboard implements this vision by making the organizational state visible at a glance. The company simulation research (BACK-059) confirmed that real-time KPIs, activity feeds, and spatial floor plans are standard patterns in management-sim games and enterprise orchestration UIs. The toggleable views let users switch between a process-centric (task pipeline) and organizational-centric (floor plan) perspective.

**Key implications:**
- Chat is accessible at `/chat` and remains full-featured
- The left navigation sidebar appears on all pages, maintaining context across routes
- `DashboardState` is a separate state class handling aggregation so the dashboard can load independently of chat state

**Status:** Confirmed by principal.

---

## DEC-026 — kaits: Dual-path execution with unified task model and subscription licensing compliance (2026-03-17)

**Decision:** kaits uses a dual-path execution architecture with a unified task model:

1. **Two agent classes:** Automation agents (heartbeat-driven, API pay-per-token, run 24/7) and subscription agents (human-initiated, use LLM subscription like Claude Max, only run when the human starts them).

2. **Unified task model:** Tasks and "briefings" are the same entity. Every task has a description (the briefing), source (who created it), target (who executes it), and a human-review flag. Tasks targeted at subscription agents **always** require mandatory human review and explicit "Execute" action. This is a legal compliance requirement, not optional.

3. **Any agent (or human) can be the source of a task.** A heartbeat agent discovers a problem and creates a task. A subscription agent during a session with the human identifies follow-up work and creates tasks (like creating BACK-NNN entries during a conversation). The human has an idea and drafts a task. The source is always tracked. The only hard rule is about *execution*, not *creation*: tasks targeted at subscription agents require human review before execution.

4. **Briefing-first process standard:** Before any task is executed, a proper task description must exist — scope, context, acceptance criteria. Any agent (automated or subscription) can help the human refine ideas into proper tasks. Execution only begins after the description is ready.

5. **Communication between agent classes:** Subscription → automation is direct (human is present, can delegate via tool/MCP). Automation → subscription is indirect: automation agent creates a task targeted at a subscription agent, it appears in the unified task panel with "human review required" flag, human reviews and clicks Execute. The automation agent **never** directly invokes a subscription. The human always bridges the gap.

5. **Shared state:** Both agent classes access the same event log, memory, task tree, and process files. Full context continuity across the boundary.

**Rationale:** LLM subscription licenses (Claude Max, ChatGPT Plus, etc.) are for human-initiated, human-supervised interactive use. Automated invocation violates terms. The dual-path design ensures compliance by construction — there is no code path where automation triggers a subscription agent. The human is always the bridge. The unified task model avoids a separate "briefing" system and keeps everything task-centered (DEC-024). The briefing-first standard enforces clarity before token spend and implements the "human programs the agent" principle (PRD §4.4).

**Key implications:**
- Unified task panel in UI shows all tasks regardless of source/target, with filtering
- Tasks from automation agents targeted at subscription agents show "needs your review" indicator
- "Execute" button on reviewed tasks launches the subscription agent with task pre-loaded
- Task description format becomes a first-class schema (source, target, scope, context, acceptance criteria, human-review flag)
- Provider abstraction gains a `SubscriptionProvider` class alongside `APIProvider` classes
- The human bottleneck for subscription tasks is a feature (legal compliance + quality gate), not a limitation

**Status:** Confirmed by principal.

---

## DEC-025 — kaits: LLM-provider independence as architectural constraint (2026-03-17)

**Decision:** kaits must be as independent from specific LLM providers as possible. All agent execution, heartbeat loops, tool use, and multi-channel access must be generic and provider-agnostic. The existing provider abstraction (AnthropicProvider + OpenAIProvider) is the right pattern — extend it, never bypass it. No provider-specific features should leak into core architecture. Building with Claude Code does not mean building for Claude only.

**Rationale:** The LLM landscape moves too fast to bet on a single provider. Enterprise customers require model flexibility. The core engineering philosophy (DEC-001: minimal dependencies, maximum ownership) applies especially here — thin abstractions over provider APIs, not framework lock-in.

**Status:** Confirmed by principal.

---

## DEC-024 — kaits: Task-centered UI with personal assistant as primary interface (2026-03-17)

**Decision:** The frontend must shift from chat-centered to **task-centered**. The primary UX flow is: describe a task → assign it to an agent, team, or department (in the company simulation paradigm) → monitor progress. The user's primary contact point into the virtual organization is their **personal assistant** — an always-on agent that mediates between the human and the rest of the agent organization. Chat remains important but serves the task flow, not the other way around.

**Rationale:** Principal feedback — the current chat-first UI doesn't reflect the product vision. kaits is about managing work through a virtual organization, not chatting with individual agents. The personal assistant pattern aligns with DEC-020 (company simulation) and the original vision items (always-on key agent, multi-channel access). The assistant is the user's "desk" — everything flows through it.

**Key implications:**
- Dashboard home should show tasks/projects, not agent cards
- Agent selection happens in context of task assignment, not standalone
- Personal assistant agent is architecturally privileged (always running, multi-channel, manages other agents)
- Chat is a tool within task context, not the primary navigation

**Status:** Confirmed by principal.

---

## DEC-023 — kaits: Configuration and logging — adapt yaafc-pt patterns with minimal dependencies (2026-03-14)

**Decision:** Adopt the *patterns* from yaafc-pt (hierarchical config, structured logging, custom formatters, rotating file handlers) but implement them using Python standard library + `python-dotenv` only. Do not adopt Dynaconf, platformdirs, or loguru.

**Implementation (3 backlog items):**
- **BACK-034** `.env` loading + provider key validation — `python-dotenv` loads `.env` at app startup. Early validation raises clear `ProviderError` when API key is missing.
- **BACK-035** Centralized config module (`kaits/config.py`) — `Settings` dataclass replaces scattered hardcoded defaults (DB path, model defaults, app name). Layer: defaults → `.env` → env vars.
- **BACK-036** Structured logging with `logging.config.dictConfig` — console handler (human-readable), rotating JSON file handler, verbosity driven by `LOG_LEVEL` env var. Custom JSON formatter inspired by yaafc-pt's `YaafcJSONFormatter`.

**Rationale:** The reference repo (yaafc-pt) uses Dynaconf, platformdirs, and Rich for config/logging — solid patterns but heavy dependencies. Per DEC-001 (minimal dependencies, maximum ownership), the same outcomes are achievable with `python-dotenv` (7 lines of code we'd otherwise write ourselves, widely used, no transitive deps), stdlib `logging.config.dictConfig`, and stdlib `dataclasses`. The `python-dotenv` dependency is justified because it handles `.env` file parsing edge cases (quoting, escaping, multiline values) and is a single-purpose, well-maintained package with no transitive dependencies.

**Key patterns adopted from yaafc-pt:**
- Hierarchical config (defaults → file → env vars)
- Structured JSON log output for production
- Custom formatter classes for JSON and human-readable output
- Rotating file handler (prevents unbounded log growth)
- Verbosity-driven log levels per module

**Status:** Confirmed by principal.

---

## DEC-022 — kaits: Frontend design direction — pragmatic RPG with enterprise acceptability (2026-03-13)

**Decision:** Adopt a three-phase frontend design strategy: (A) immediate polish — fix inconsistencies, surface existing data (XP progress, personality, gate enforcement, promotion toasts), (B) incremental RPG elements — level-tiered card visuals, character sheet cards, stat displays, party status, (C) voice-first improvements as voice mode matures. Three alternatives were evaluated:

- **Alternative A "Clean Dashboard"**: Minimal evolution. Fix sizing inconsistencies, add XP progress bars, dynamic agent status, promotion toasts, gate enforcement in creator. Stock Radix components, no visual identity change. Effort: Low.
- **Alternative B "RPG Command Center"**: Gamified UI. Character sheet cards, level-gated border/glow tiers, promotion ceremony overlays, avatar XP rings, mission-style chat header, party status bar, dynamic accent per agent tier. Effort: Medium-high.
- **Alternative C "Voice-First Conversational"**: Voice as primary input with centered voice orb, minimal chat chrome, horizontal agent-switcher pills, ambient XP, responsive-first layout, quick-create flow. Effort: Medium.

**Chosen path:** A now → cherry-pick B elements incrementally → voice improvements from C as BACK-028 matures. RPG gamification must remain professional enough for enterprise decision makers — the game layer enhances efficiency and engagement without alienating corporate stakeholders who may not yet understand gamified productivity tools.

**Rationale:** The frontend review identified a significant gap between the product vision (RPG agent management) and the current UI (generic AI dashboard). The data model has levels, XP, traits, gates, and progression — but almost none of it is visible in the UI. Alternative A is low-effort and fixes real bugs (sizing mismatches, missing state display, gate enforcement). Alternative B aligns with the product vision but requires more design work. Alternative C's voice-first approach is the long-term direction (DEC-021) but depends on voice maturity. The pragmatic path delivers immediate value while building toward the full vision.

**Key review findings driving this decision:**
- XP progress bar, promotion notifications, personality fields, autonomy, and live status all exist in state but are invisible in UI
- Gate violations not enforced in creator (junior can select autonomous + Opus)
- Select/textarea sizing inconsistent with inputs in creator
- Voice controls visually under-weighted despite DEC-021 priority
- No responsive design (fixed 320px sidebar, desktop-only)
- No accessibility (aria labels, focus management, keyboard navigation)

**Status:** Confirmed by principal.

---

## DEC-021 — kaits: Voice interaction as first-class interaction mode (2026-03-13)

**Decision:** Voice interaction (speech input and spoken output) is a first-class interaction mode for kaits agents, not a secondary feature. Users should be able to talk to agents and hear responses, alongside the existing text chat. This is paramount for simplifying intent description — speaking is faster and more natural than typing for many interactions, especially when describing complex goals, giving feedback, or brainstorming with agents.
**Rationale:** Claude's voice mode demonstrates that speech-to-speech AI interaction dramatically lowers the barrier to interaction. For a product where the primary value is conversing with agents (DEC-013), voice removes the friction of typing. The devcontainer already has audio passthrough configured. Voice also reinforces the "game feel" — talking to your AI team members is more immersive than typing at them. Virti (a training sim) reports that speech-to-speech interaction makes simulations feel "dramatically more real." This aligns with kaits's goal of making agent management engaging for human participants.
**Status:** Confirmed by principal.

## DEC-020 — kaits: Company simulation as long-term product direction (2026-03-13)

**Decision:** Extend kaits from an agent orchestrator into a company simulation / digital twin platform. Users design departments, processes, and organizational structures populated by AI agents. The simulation bridges RPG gamification (agents level up, unlock capabilities) with organizational design (departments, workflows, team synergy). Phased approach: Phase 1-2 strengthens the RPG core, Phase 3 adds organizational structure (departments, process templates, org chart), Phase 4+ enables digital twin mode (mirror real companies, scenario planning, benchmarking).
**Rationale:** kaits occupies a unique intersection — real AI agents doing real work, organized as a game company simulation, with RPG progression. No existing product combines business simulation games (fun but fictional), agent frameworks (functional but no org metaphor), and digital twin platforms (analytical but no gamification). Research into Software Inc., Game Dev Tycoon, Factorio, and agent-based modeling confirms viable design patterns. The company metaphor is a natural extension of the RPG model already in place.
**Status:** Vision — confirmed by principal.

## DEC-019 — kaits: Agent creation as guided character creator with free-text personality (2026-03-13)

**Decision:** Agent creation uses a guided RPG character creator flow (Role → Specialization → Stat Allocation → Equipment → Review), not a raw YAML editor. YAML becomes an export/import format validated against progression rules — the database is the source of truth. On top of the structured RPG attributes, users can define free-text personality specifications: character traits (tone, communication style), simulated dispositions (cautiousness, boldness, creativity bias, risk tolerance), and behavioral guidelines. LLMs can interpret these free-text fields at runtime, going beyond what algorithmic RPG systems could do — the combination of structured stats (gated by progression) and free-text personality (unconstrained creative expression) gives agents both mechanical depth and narrative character.
**Rationale:** RPG games historically limited character definition to numeric stats because algorithms can only process structured data. With LLMs, free-text character traits become functionally meaningful — a "cautious" agent actually behaves cautiously. This solves the YAML editor tension: structured attributes (model, tools, autonomy) are gated by the progression system, while personality/behavioral fields are open for creative expression at any level. Research into D&D 5e, Baldur's Gate 3, Path of Exile, and WoW confirms the hybrid Role + Specialization + Constrained Point-Buy model as the most engaging pattern. Server-side validation prevents "save file editing" bypass.
**Status:** Confirmed by principal.

## DEC-018 — kaits: SQLite write-through cache for conversation persistence (2026-03-12)

**Decision:** Persist chat histories using stdlib `sqlite3` with a write-through cache pattern. The in-memory `histories` dict remains the reactive source of truth for the UI; SQLite is the durable backing store. DB operations run in a thread via `asyncio.to_thread` to avoid blocking async handlers.
**Rationale:** Minimal dependencies (stdlib only, no ORM). Consistent with the company's core engineering philosophy. SQLite is sufficient for a single-user application. Write-through keeps the implementation simple — no cache invalidation needed.
**Status:** Confirmed.

## DEC-017 — kaits: Worktree strategy in devcontainer (2026-03-10)

**Decision:** Use `/workspace/.worktrees/` (gitignored) for manual worktrees. Agent tool's `isolation: "worktree"` auto-manages its own worktrees.
**Rationale:** `/workspace` is the host-mounted directory, so worktrees survive container restarts. Non-persistence is achieved by the workflow itself — worktrees are temporary, merged, and deleted. Placing inside `/workspace` avoids orphaned git metadata that would occur with `/tmp`. No devcontainer config change needed. Option 2 (`/tmp`) risks data loss on restart; option 3 (separate mount) is over-engineered.
**Status:** Confirmed by principal.

## DEC-016 — kaits: Agent ecosystem as long-term vision (2026-03-10)

**Decision:** Document the MMORPG-inspired agent ecosystem (multi-user agent teams, marketplace, leaderboards) as Phase 4+ vision. Not an MVP concern, but informs architectural decisions (portable identity, serializable skills, auditable XP).
**Rationale:** Principal's vision. Natural extension of the RPG model. Documented to prevent premature over-engineering while preserving the direction.
**Status:** Vision — confirmed by principal.

## DEC-015 — kaits: RPG-style gamification of agent definition (2026-03-10)

**Decision:** Agent capabilities are gated by an RPG-inspired leveling system. Levels (Junior → Mid → Senior → Principal) control model quality, context budget, tool slots, autonomy defaults, and retry budget. XP is earned from task completion, quality ratings, and efficiency metrics.
**Rationale:** Creates cost discipline (junior agents use cheaper models), earned trust (autonomy increases with track record), and an intuitive UX metaphor. Makes agent management feel like outfitting RPG characters.
**Status:** Confirmed by principal. Gating is informational-only in MVP; functional in Phase 2.

## DEC-014 — kaits: Hierarchical task structure (2026-03-10)

**Decision:** Tasks support parent-child nesting (directory tree structure). PM agent decomposes tasks automatically; users can restructure via dashboard.
**Rationale:** Real work is hierarchical. "Build the website" contains "design landing page" contains "write hero copy." Flat task lists don't capture this.
**Status:** Confirmed by principal. Not in MVP; Phase 1.

## DEC-013 — kaits: Conversation as MVP core value (2026-03-10)

**Decision:** All three MVP agents are conversational (chat interface for each). Conversation is the primary interaction model, not a secondary feature.
**Rationale:** The real value in MVP is talking to agents. The dashboard frames the experience; conversation *is* the experience. Upgraded from "chat with one agent" to "chat with all agents."
**Status:** Confirmed by principal.

## DEC-012 — kaits: Reflex streaming confirmed (2026-03-10)

**Decision:** Reflex streaming capability is confirmed — no spike needed.
**Rationale:** Reflex uses WebSockets by default for all client-server communication. LLM streaming works via async generators with `yield` in event handlers; each `yield` pushes a state delta over the WebSocket. The official `reflex-chat` app demonstrates this with OpenAI. Same pattern applies to Anthropic SDK. Risk item removed from PRD.
**Status:** Confirmed via research.

## DEC-011 — kaits: Autonomous iteration pattern from autoresearch (2026-03-10)

**Decision:** Adopt Karpathy's autoresearch principles as a core agent design pattern in kaits.
**Rationale:** autoresearch demonstrates a clean loop: receive objective → plan → execute (time-boxed) → evaluate against metric → accept/reject → iterate. Key principles: human programs the agent not the code, fixed evaluation metrics, implicit memory via history, single-agent simplicity first, minimal abstraction. These align with kaits's design goals and complement the autonomy boundary system.
**Status:** Confirmed by principal.

## DEC-010 — kaits: Timeline and pressure (2026-03-10)

**Decision:** 1-2 month rough timeline. No client pressure — build it right.
**Rationale:** Bernhard is fully funded until Sep 2027. Quality over speed. No external deadline.
**Status:** Confirmed by principal.

## DEC-009 — kaits: MVP definition (2026-03-10)

**Decision:** Smallest valuable thing = Reflex dashboard showing 3 hardcoded agents with status + chat interface to one of them.
**Rationale:** Concrete, demoable artifact. Validates Reflex, agent display, and basic interaction without over-engineering.
**Status:** Confirmed by principal.

## DEC-008 — kaits: Memory model (2026-03-10)

**Decision:** File-based memory as starting point. Future consideration: vector-db indexing layer + MCP server for intelligent file retrieval.
**Rationale:** Files are simple, human-readable, and quasi-standard. Scaling concern acknowledged — large/many files degrade context. A vector-db index + retrieval agent is a plausible evolution path but not needed for MVP.
**Status:** Working assumption, confirmed by principal.

## DEC-007 — kaits: Always-on cost strategy (2026-03-10)

**Decision:** Start with Claude/OpenAI API. Design for swappable backends. Self-hosted models (vLLM, Ollama) as future option when quality is comparable.
**Rationale:** API gives immediate quality. Low financial risk (pay-per-use). Architecture must not lock in. Some agents may be self-hosted earlier than others.
**Status:** Confirmed by principal.

## DEC-006 — kaits: Task model (2026-03-10)

**Decision:** Free-text prompt → master/PM agent analyzes → structured format → backlog record → handoff when ready.
**Rationale:** Mirrors the projectious.work workflow. PM agent owns task intake, structuring, and scheduling. Keeps human interface simple (just talk) while maintaining structured tracking.
**Status:** Confirmed by principal.

## DEC-005 — kaits: Agent-to-agent communication (2026-03-10)

**Decision:** Use the structured handoff format (already in use at projectious.work) as the inter-agent message protocol.
**Rationale:** Battle-tested in current workflow. Provides structured context passing. Can evolve into a message queue later without breaking the format.
**Status:** Working assumption, confirmed by principal.

## DEC-004 — kaits: Agent definition format (2026-03-10)

**Decision:** Dual format — YAML-based agent definitions + UI builder for visual editing.
**Rationale:** YAML gives developers version-controllable, composable definitions. UI builder lowers the barrier for non-technical users and provides a visual experience. Both produce the same underlying schema.
**Status:** Confirmed by principal.

## DEC-001 — kaits: Frontend framework choice (2026-03-10)

**Decision:** Use Reflex.dev for the web dashboard.
**Rationale:** Bernhard's Python skills make Reflex the sweet spot. Python ecosystem aligns with AI tooling. Investigated alternatives; Reflex confirmed as best fit.
**Status:** Confirmed by principal.

## DEC-002 — kaits: Step-wise development approach (2026-03-10)

**Decision:** Start with basic agent management and web dashboard; Kubernetes deployment and advanced features come later.
**Rationale:** Reduces initial complexity. Allows early validation of core concepts before infrastructure investment.
**Status:** Confirmed by principal.

## DEC-003 — kaits: Multi-model support (2026-03-10)

**Decision:** Support any AI with API — Claude, OpenAI, self-hosted (vLLM, Ollama), and others.
**Rationale:** Enterprise flexibility requirement. No vendor lock-in. Self-hosted models (vast.ai research exists) are a key differentiator.
**Status:** Confirmed by principal.

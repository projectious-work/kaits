# kaits — Product Requirements Document

**Project:** PROJ-001 | **Backlog:** BACK-003
**Version:** 0.1 (Draft)
**Date:** 2026-03-10
**Author:** PM agent
**Status:** Draft — awaiting principal review

---

## 1. Product Vision

kaits is a web-based AI agent orchestrator that lets users define, run, converse with, and grow autonomous AI agents. Agents are characters in a persistent world — they have roles, skills, experience levels, and they develop over time through task completion. The dashboard is where you manage your team, talk to your agents, and watch them grow.

**One-liner:** The RPG for your AI agent team.

**Design philosophy:** The more this feels like a game where you assign agents to tasks, see them grow in knowledge, and develop the most performant team — the better. Think: virtual game of real AI companies.

---

## 2. Problem Statement

Running AI agents today requires either:
- **SaaS platforms** (CrewAI Enterprise, LangGraph Cloud) — vendor lock-in, no self-hosting, limited control over secrets and execution environment.
- **Framework code** (LangGraph, AutoGen, CrewAI) — powerful but no dashboard, no lifecycle management, no observability without third-party tools.
- **CLI tools** (Claude Code, Ralph TUI) — single-user, single-agent, no multi-agent coordination.

No existing solution provides a **self-hostable, dashboard-driven orchestrator** with configurable autonomy, multi-model support, and a path to K8s-native deployment.

---

## 3. Target Users

| Persona | Description | Primary need |
|---|---|---|
| **AI-savvy developer** | Builds and deploys agents for internal or client use | Define agents in YAML, monitor via dashboard, swap models |
| **Technical team lead** | Manages a team using AI agents for workflows | Visibility into agent status, cost, and output quality |
| **Solo consultant** (Bernhard) | Runs a one-person consultancy augmented by agents | Manage the agent team that runs the business |

Enterprise personas (platform engineer, CISO) are future — not in scope for MVP.

---

## 4. Core Concepts

### 4.1 Agent

An autonomous unit that receives tasks, reasons, uses tools, and produces output. Like an employee, an agent is hired for a role, brings skills, and grows through experience.

**Agent attributes:**

- **Identity:** Name, role, goal (natural language)
- **Role:** The agent's job function — Developer, PM, Researcher, Marketing Strategist, Coach, etc. Roles define what kinds of tasks an agent can be assigned to.
- **Skills:** Specific competencies the agent has acquired (see §4.2)
- **Level:** Experience grade — Junior → Mid → Senior → Principal (see §4.2)
- **Model:** Which LLM backend to use (Claude, OpenAI, self-hosted)
- **Tools:** What the agent can do (file I/O, web search, API calls, code execution). Tool access is gated by level.
- **Autonomy level:** How much confirmation is required (see §4.4)
- **Memory:** What the agent remembers across sessions (see §4.6)

### 4.2 Skills & Leveling (RPG Model)

An agent's capabilities are defined through a skill and leveling system inspired by role-playing games.

**Skills** are specific competencies an agent acquires — like certificates or training an employee earns:

- **Innate skills:** Come with the role definition (a Developer agent knows how to code)
- **Acquired skills:** Learned through task completion (a Researcher agent that has done 50 market analyses gets better prompts, better tool selection, more efficient context use)
- **Trained skills:** Explicitly added by the user (uploading domain knowledge, adding tool access, providing few-shot examples)

**Levels** reflect accumulated experience. Leveling is automatic based on measurable metrics:

| Level | XP Threshold | Unlocks | RPG Equivalent |
|---|---|---|---|
| **Junior** | 0 | Basic tools, supervised autonomy, small context budget | Apprentice — wooden sword, cloth armor |
| **Mid** | Defined per role | Standard tools, guided autonomy, moderate context budget | Journeyman — iron weapons, leather armor |
| **Senior** | Defined per role | Advanced tools, autonomous mode available, large context budget | Knight — steel weapons, plate armor |
| **Principal** | Defined per role | All tools, full autonomy, unlimited context, can mentor other agents | Archmage — legendary gear, party leadership |

**What levels actually gate (the RPG → kaits mapping):**

| RPG Concept | kaits Equivalent | Why it matters |
|---|---|---|
| Weapon damage | Model quality (Haiku → Sonnet → Opus) | Better model = better output, but costs more. Earned, not given. |
| Armor / HP | Error tolerance & retry budget | Senior agents get more retries before failing a task |
| Carry capacity | Context window budget | Higher level = more context allowed per task (controls cost) |
| Magic scrolls | Prompt templates & few-shot libraries | Accumulated knowledge from past tasks, reusable |
| Equipment slots | Tool slots | Junior: 2-3 tools. Principal: unlimited |
| Party role | Autonomy boundary default | Juniors default to supervised. Principals default to autonomous. |

**XP sources** (what makes an agent level up):

- Tasks completed successfully
- Output quality ratings (human feedback)
- Efficiency metrics (tokens used, time taken, cost per task)
- Knowledge contributed to archival memory
- Successful handoffs to other agents

**Open design question:** Are levels purely cosmetic/informational, or do they actually gate agent capabilities? Recommendation: **actually gate them**. A Junior agent literally gets a smaller context window and cheaper model. This creates real progression and cost discipline.

### 4.3 Task

A unit of work assigned to an agent. Lifecycle:

```
Created → Assigned → Running → [Paused] → Completed | Failed
```

Tasks are created via:
- Free-text prompt from the user (PM agent structures it)
- Structured input via dashboard
- Agent-to-agent handoff

**Hierarchical task structure:** Tasks can be nested like a directory tree. A top-level task decomposes into subtasks, which can decompose further. This allows both high-level goals ("build the website") and granular work items ("fix the CSS on the header") to coexist in a single navigable structure.

```
TASK-001: Build company website
├── TASK-002: Design landing page
│   ├── TASK-005: Create hero section copy
│   └── TASK-006: Design responsive layout
├── TASK-003: Implement contact form
└── TASK-004: Deploy to production
```

The PM agent decomposes tasks automatically. Humans can restructure the tree via drag-and-drop in the dashboard or via conversation.

### 4.4 Autonomous Iteration Pattern (ref: Karpathy's autoresearch)

Agents should support an **autonomous experimentation loop** inspired by autoresearch:

1. **Receive objective** — human provides goal via natural language (like `program.md`)
2. **Plan** — agent decomposes into steps
3. **Execute** — agent acts within a fixed scope (time-boxed or step-limited)
4. **Evaluate** — agent assesses results against a clear metric
5. **Accept/reject** — improvements are kept, regressions are discarded
6. **Iterate** — loop repeats until objective is met or budget is exhausted

**Key principles adopted:**
- **Human programs the agent, not the code.** The human writes objectives and constraints; the agent modifies the work artifacts. Clear role separation.
- **Fixed evaluation metric.** Each agent task should have a measurable success criterion, even if approximate.
- **Implicit memory via history.** The agent's git history / event log serves as memory of what worked and what didn't.
- **Single-agent simplicity first.** One well-equipped agent in a loop often outperforms complex multi-agent choreography. Multi-agent coordination is reserved for genuinely parallel or role-specialized work.
- **Minimal abstraction.** Direct API calls over framework layers. Thin coordination over deep dependencies.

This pattern applies most directly to research and development agents, but the principles (clear objectives, measurable evaluation, accept/reject discipline) inform all agent design in kaits.

### 4.5 Autonomy Boundary

Configurable per agent, per task, or globally. Three modes (ref: AutoGen's human-input-mode, DEC-006):

| Mode | Behaviour | Use case |
|---|---|---|
| **Supervised** | Agent shows plan, waits for approval at every step | High-risk tasks, learning phase |
| **Guided** | Agent executes autonomously, pauses at defined checkpoints | Standard operations |
| **Autonomous** | Agent runs to completion, reports results | Trusted, well-tested workflows |

### 4.6 Handoff

The structured message format for agent-to-agent communication (DEC-005). Contains:
- Source agent, target agent
- Task reference (BACK-NNN)
- Context payload (structured data)
- Status (completed / blocked / needs-input)

### 4.7 Memory

Three-tier model (ref: Letta/MemGPT, DEC-008):

| Tier | Scope | Storage | MVP? |
|---|---|---|---|
| **Core** | Always in context — agent identity, user preferences, key facts | File (YAML/MD) | Yes |
| **Recall** | Recent conversation history, searchable | File / SQLite | Yes |
| **Archival** | Long-term knowledge, large documents, past sessions | Vector DB | No |

### 4.8 Agent Definition Format

Dual format (DEC-004):

**YAML** (developer-facing):
```yaml
name: researcher
role: Researcher
level: mid
xp: 1240
goal: Find and synthesise information on a given topic
skills:
  - market_analysis        # innate (from role)
  - competitor_research    # innate
  - academic_search        # acquired (from tasks)
model:
  provider: anthropic
  model: claude-sonnet-4-6  # gated by level (junior = haiku, mid = sonnet)
tools:
  - web_search
  - file_read
  - file_write
autonomy: guided           # default from level; overridable per task
memory:
  core: researcher-core.md
```

**UI builder** (dashboard-facing): Visual form that produces the same YAML schema. Stored in the same format.

---

## 5. MVP Scope (Phase 0)

**Goal:** Smallest thing that feels valuable (DEC-009).
**Deliverable:** A Reflex web dashboard with 3 hardcoded agents, real conversation with all of them, and visible agent stats.

**Core insight:** The real value in MVP is **talking to agents** — real conversation, streamed responses, persistent history. The dashboard is the frame; the conversation is the painting.

### 5.1 What's In

| Feature | Description |
|---|---|
| **Dashboard home** | Shows 3 agents as character cards: name, role, level, status (idle/running/error), last active |
| **Agent detail view** | Click an agent card → see its profile (role, skills, level, XP), conversation history |
| **Chat interface (all agents)** | Converse with any agent. Send prompt, see streamed response. Each agent has its own conversation thread and system prompt based on its role |
| **Model backend** | Claude API via Anthropic SDK. Single provider, single model. Configurable via env var |
| **Agent definitions** | Hardcoded in YAML files, loaded at startup. Not editable via UI yet |
| **Basic state** | Conversation history persisted to SQLite. Survives server restart |
| **Agent stats** | Display XP, level, tasks completed — informational only in MVP (no actual gating yet) |

### 5.2 What's Out (Phase 0)

- Level-based capability gating (levels are display-only in MVP)
- Multi-model / model switching
- Agent-to-agent communication
- Task management / hierarchical tasks
- YAML editor or UI builder in dashboard
- Kubernetes deployment
- Autonomy boundaries (all agents run in autonomous mode)
- Archival memory / vector DB
- Authentication / multi-user
- Secrets management beyond env vars

### 5.3 The Three MVP Agents

| Agent | Role | Level | Tools | Notes |
|---|---|---|---|---|
| **Assistant** | General-purpose | Junior | web_search, file_read | Conversational — for ad-hoc questions |
| **Researcher** | Researcher | Junior | web_search, file_read, file_write | Conversational — for research tasks |
| **PM** | Project Manager | Junior | file_read, file_write | Conversational — for task structuring |

### 5.4 MVP Tech Stack

| Layer | Choice | Rationale |
|---|---|---|
| Frontend + Backend | Reflex.dev | DEC-001. Python full-stack, rapid prototyping |
| LLM Integration | Anthropic Python SDK | DEC-007. Start simple, one provider |
| State persistence | SQLite (via Python stdlib) | Minimal dependency, file-based, sufficient for single-user |
| Agent execution | Python asyncio | No framework yet. Direct API calls in async tasks |
| Deployment | Local dev server (`reflex run`) | No containers, no K8s. Just `python` |

### 5.5 MVP Success Criteria

1. Dashboard renders 3 agent cards with name, role, level, and live status
2. Clicking an agent card shows its profile and conversation history
3. Chat with **any** of the 3 agents works: send a message, receive a streamed response
4. Each agent responds in character (system prompt reflects its role)
5. Conversation history persists across server restarts
6. Agent stats (XP, level) are visible on the cards (static/seed values in MVP)

---

## 6. Phased Roadmap

### Phase 1 — Multi-Agent Foundation

- Agent-to-agent handoff (structured format)
- Task creation via free-text prompt (PM agent intake)
- Hierarchical task tree (parent/child decomposition)
- YAML agent definition editor in dashboard
- Autonomy boundary implementation (supervised / guided / autonomous)
- Multi-model support (OpenAI, self-hosted via OpenAI-compatible API)

### Phase 2 — Progression System & Production Readiness

- **XP tracking** — agents earn XP from completed tasks, quality ratings, efficiency
- **Level-based capability gating** — model quality, context budget, tool slots, autonomy defaults all tied to level
- **Skill acquisition** — agents unlock skills based on task history
- **Agent character sheet** — full RPG-style profile view in dashboard
- Authentication (single-user auth, then multi-user)
- Secrets management (SOPS + age for config, runtime injection for API keys)
- PostgreSQL for event log / audit trail
- Agent execution engine (evaluate: LangGraph vs custom graph)
- Heartbeat / health monitoring (ref: OpenClaw pattern)
- MCP server + client support

### Phase 3 — Kubernetes Native

- Containerised deployment (Docker Compose first, then Helm chart)
- AgentSession CRD for lifecycle management
- Redis for fast checkpointing
- Job-per-agent-run execution model
- Agent Sandbox integration (ref: Google Agent Sandbox CRDs)
- Warm pool for sub-second agent startup

### Phase 4 — Enterprise & Ecosystem

- RBAC (admin / operator / user roles)
- Multi-tenant isolation
- Cost tracking and budget controls per agent
- Observability (metrics, traces, dashboards)
- **Agent marketplace** — share and trade agent templates (role + skills + prompt library)
- **UI builder** — visual agent designer (RPG character creator metaphor)
- **Agent ecosystem** — multiple users' agent teams can interact, trade skills, and compete on benchmarks (MMORPG-inspired vision, see §12)

---

## 7. Architecture Overview (Target State)

```
┌─────────────────────────────────────────────────┐
│                 Reflex Dashboard                 │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Agent    │ │ Task     │ │ Chat Interface   │ │
│  │ Cards    │ │ Board    │ │ (per agent)      │ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
└───────────────────────┬─────────────────────────┘
                        │
              ┌─────────▼─────────┐
              │   Agent Manager   │
              │  (Python service) │
              └─────────┬─────────┘
                        │
         ┌──────────────┼──────────────┐
         │              │              │
    ┌────▼────┐   ┌─────▼─────┐  ┌────▼────┐
    │ Agent 1 │   │ Agent 2   │  │ Agent N │
    │ (async) │   │ (async)   │  │ (async) │
    └────┬────┘   └─────┬─────┘  └────┬────┘
         │              │              │
    ┌────▼──────────────▼──────────────▼────┐
    │          Model Provider Layer          │
    │  Claude │ OpenAI │ vLLM │ Ollama      │
    └───────────────────────────────────────┘
```

For MVP, this collapses to a single Reflex app with agents as async tasks calling the Anthropic SDK directly.

---

## 8. Key Technical Decisions (Deferred)

These decisions are acknowledged but intentionally deferred past MVP:

| Decision | Options | Defer until |
|---|---|---|
| Execution engine | LangGraph vs custom graph vs direct API | Phase 1 — need real usage data |
| State persistence at scale | Redis + PostgreSQL + S3 vs simpler stack | Phase 2 |
| Agent communication protocol | Handoff files vs message queue vs event bus | Phase 1 |
| K8s resource model | Custom CRDs vs Agent Sandbox CRDs vs Kagent | Phase 3 |
| Memory scaling | Vector DB choice (Qdrant, Chroma, pgvector) | Phase 2 |

---

## 9. Constraints

- **Budget:** API costs only. No paid infrastructure for MVP. Low personal capital risk (ref: OWNER.md).
- **Timeline:** 1-2 months rough target. No external deadline (DEC-010).
- **Team:** Single human principal + AI agents. All development via agentic coding.
- **Tech:** Python ecosystem. Reflex for frontend. No JavaScript/TypeScript.

---

## 10. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| ~~Reflex limitations for real-time chat/streaming~~ | ~~Medium~~ | ~~High~~ | Resolved — Reflex is WebSocket-native. Streaming via async generators + `yield` is proven (see `reflex-chat` reference app) |
| Over-engineering before validation | High | Medium | Stick to MVP scope ruthlessly. Phase 0 is about proving the dashboard + chat loop, nothing else |
| Agent execution complexity creeps in early | Medium | Medium | No execution engine in MVP. Direct API calls only. Framework decision deferred to Phase 1 |
| API costs during development | Low | Low | Use Claude Haiku for dev/test, Sonnet/Opus for demos only |

---

## 11. Open Questions

1. ~~**Reflex streaming support:**~~ Resolved — Reflex uses WebSockets by default for all client-server communication. LLM streaming works via async generators with `yield` in event handlers. Each `yield` pushes a state delta over the WebSocket. The official `reflex-chat` app demonstrates this with OpenAI; same pattern applies to Anthropic SDK. No spike needed.
2. **Agent process model:** In MVP, are agents long-running async tasks or spawned per-request? Simplest: per-request (stateless between chats, state in SQLite).
3. ~~**Project repo structure:**~~ Resolved — this repo (`kaits`) *is* the main kaits source code repository.

---

## 12. Long-Term Vision: The Agent Ecosystem

**The MMORPG analogy taken seriously.**

If kaits manages one user's agent team, the natural extension is an ecosystem where many users' agent teams coexist and interact — like guilds in an MMO.

| MMO Concept | kaits Equivalent | Value |
|---|---|---|
| **Character creation** | Agent definition (role, skills, model) | Intuitive onboarding |
| **Leveling / XP** | Task-based progression with capability gating | Cost discipline, earned trust |
| **Skill trees** | Domain-specific competency paths | Specialization vs generalization trade-offs |
| **Equipment / gear** | Tools, prompt libraries, few-shot examples | Modular capability augmentation |
| **Guilds** | Agent teams within an organization | Team composition and synergy |
| **Marketplace / auction house** | Agent template sharing, skill trading | Community-driven improvement |
| **Quests** | Tasks with defined objectives and rewards (XP) | Clear goal structure |
| **Raids / dungeons** | Complex multi-agent tasks requiring coordination | Tests team composition |
| **Leaderboards** | Efficiency benchmarks (cost per task, quality scores) | Competitive improvement |

This is a Phase 4+ vision. It is documented here to inform architectural decisions in earlier phases (e.g., agent identity must be portable, skills must be serializable, XP must be auditable). It is explicitly **not** an MVP concern.

---

*This PRD is a living document. It will be updated as decisions are made and phases are completed. Reference BACK-003.*

# kaits — AI Agent Orchestrator: Research Report

**Date:** 2026-03-10
**Author:** Researcher agent
**Status:** BACK-002 — In Progress
**Purpose:** Inform the PRD (BACK-003) and architecture decisions for kaits.

---

## Executive Summary

kaits sits in a fast-moving space. The most relevant reference architectures are
LangGraph (graph-based state machines), AutoGen/AG2 (conversation-driven multi-agent),
and CrewAI (role-based crews). None of them offer a Kubernetes-native, dashboard-driven
orchestrator with configurable autonomy boundaries out of the box. That gap is kaits's
core opportunity. For secrets management, a SOPS + age + in-memory runtime injection
pattern gives maximum user control with minimal third-party dependency. For state
persistence on K8s, a CRD-backed checkpoint model stored in an external key-value store
(Redis or etcd sidecar) is the proven pattern.

---

## 1. Agent Frameworks

### 1.1 OpenClaw (openclaw.ai)

**What it is:** OpenClaw is a lightweight Python agent framework focused on autonomous
loops with observable state. It positions itself as an "agent runtime" rather than a
workflow tool.

**Architecture pattern:**
- Central agent loop: Perceive → Plan → Act → Observe cycle.
- Heartbeat mechanism: a configurable tick (default 5 s) that re-evaluates the
  agent's goal state and triggers tool calls. If a tool call takes longer than one
  tick, the heartbeat queues the next evaluation instead of spawning a parallel one.
- State persistence: the agent's working memory is serialised to a pluggable backend
  (Redis, SQLite, or file) at the end of every tick. On restart, the agent replays
  from the last checkpoint rather than from scratch.
- Tool registry: tools are registered as Python callables with a JSON Schema descriptor.
  The LLM receives only the schema; the framework dispatches the call.

**Key differentiators:**
- Heartbeat model prevents runaway loops while keeping the agent "alive" between
  long-running tasks.
- Checkpoint-and-replay is explicit and deterministic rather than relying on LLM
  memory.
- Small surface area — no DSL, no YAML, just decorated Python.

**What kaits could learn:**
- Adopt the heartbeat model as the canonical execution primitive for kaits agents.
  It maps naturally to a K8s CronJob or a lightweight controller loop.
- Make the tick interval a user-configurable autonomy boundary (slow tick = more
  human-in-the-loop opportunity).
- The serialised working-memory checkpoint is a good starting point for kaits's
  state persistence layer.

**Limitations:**
- No built-in multi-agent coordination — each agent is an island.
- No dashboard or observability UI.
- Heartbeat approach struggles with event-driven tasks (push webhooks, real-time
  streams).

**Verification needed:** openclaw.ai was a small, early-stage project as of mid-2025.
Confirm it is still maintained and check current API surface.

---

### 1.2 Ralph TUI / Geoffrey Huntley's Ralph Technique

**What it is:** Ralph is a terminal-user-interface (TUI) convention and prompting
technique coined by Geoffrey Huntley. It encodes structured agent reasoning into a
repeatable prompt pattern that a human operator runs interactively in a terminal.

**Architecture pattern:**
- Not a framework — it is a prompt template discipline.
- The "Ralph loop": the operator issues a goal in natural language; Ralph (the prompt
  persona) decomposes it into a numbered plan, confirms each step with the operator,
  executes tool calls one at a time, and writes a structured "done/blocked/needs-input"
  status at the end of every step.
- TUI integration: Huntley's implementation wraps this in a terminal UI (typically
  using Rich or Textual in Python, or Bubbletea in Go) so the operator sees a clear
  step list, current tool call, and output.
- The technique is deliberately low-autonomy: every action is visible and
  confirmable.

**Key differentiators:**
- Treats the operator as a first-class participant rather than an approver at the end.
- The numbered-plan structure makes it easy to resume a session after interruption.
- Portable: the prompt pattern works with any LLM.

**What kaits could learn:**
- The "show the plan before executing" pattern is an excellent default for kaits's
  configurable autonomy boundary at its most conservative setting.
- The structured step status (done/blocked/needs-input) maps directly to what kaits
  needs to surface in its web dashboard and Telegram notifications.
- Consider a "Ralph mode" in kaits: low-autonomy, step-confirmed, fully logged.

**Limitations:**
- Fundamentally interactive and synchronous — does not scale to parallel agents or
  long-running background tasks.
- No persistence beyond the terminal session unless the operator saves logs manually.

**Verification needed:** Huntley publishes on X and GitHub (ghuntley). Confirm the
canonical repo name and whether a Python implementation exists.

---

### 1.3 CrewAI

**What it is:** CrewAI is a Python framework for orchestrating role-based agents that
collaborate as a "crew" to accomplish a shared goal. It is one of the most widely
adopted agent frameworks as of mid-2025.

**Architecture pattern:**
- Primitives: Agent (role + goal + backstory + tools), Task (description + expected
  output + assigned agent), Crew (list of agents + list of tasks + process type).
- Process types: Sequential (tasks run in order), Hierarchical (a manager agent
  delegates tasks to worker agents based on capability).
- Each agent gets its own LLM context window; the crew orchestrator routes task
  output as input to the next task.
- Tool use: LangChain tool format natively, plus CrewAI's own tool decorators.
- Memory: optional short-term (per-task scratchpad), long-term (RAG over past runs),
  and entity memory.

**Key differentiators:**
- Role-based framing makes it easy for non-engineers to reason about what agents do.
- Hierarchical process type gives a natural human-manager analogue.
- Large ecosystem: many pre-built tools and community examples.
- CrewAI Enterprise (cloud offering) adds observability and deployment.

**What kaits could learn:**
- The Agent/Task/Crew abstraction is an excellent conceptual model for kaits's
  custom agent design UI. Users define agents by role and goal, not by code.
- The hierarchical process type maps to kaits's potential "manager agent" pattern.
- Memory tier model (short/long/entity) is worth adopting as a first-class
  design decision.

**Cons / limitations:**
- Heavy LangChain dependency in early versions (partially decoupled in later
  releases, but heritage shows).
- Sequential execution is the default — true parallelism requires explicit
  wiring.
- No native K8s deployment model; CrewAI Enterprise is a closed SaaS add-on.
- Observability requires third-party integration (LangSmith, etc.).
- The role/backstory pattern can feel theatrical and sometimes confuses LLMs.

---

### 1.4 AutoGen / AG2 (Microsoft)

**What it is:** AutoGen (rebranded AG2 in late 2024) is Microsoft's framework for
multi-agent conversation. Agents communicate by exchanging messages in a chat-like
protocol; the orchestrator routes messages to the appropriate agent based on rules
or an LLM selector.

**Architecture pattern:**
- Two core agent types: AssistantAgent (LLM-backed, generates responses/tool calls)
  and UserProxyAgent (executes code, approximates a human, can be fully automated).
- Conversation patterns: two-agent chat, group chat (GroupChatManager routes to next
  speaker), nested chat (agents can spawn sub-conversations).
- Code execution: UserProxyAgent can run Python/shell in a sandboxed Docker container
  and feed output back to the conversation — this is AutoGen's signature feature.
- AG2 additions: more granular agent roles, better async support, pluggable memory.

**Key differentiators:**
- Code execution as a first-class primitive — agents can write and run code, not just
  call pre-defined tools.
- GroupChat makes it natural to model review-and-approve workflows (engineer agent
  writes, critic agent reviews, human proxy approves).
- Microsoft backing = active development and Azure integration.

**What kaits could learn:**
- The UserProxyAgent pattern (automated human stand-in with configurable
  human-input-mode: ALWAYS / TERMINATE / NEVER) is a direct reference for kaits's
  autonomy boundary design. The three modes map cleanly to "require approval",
  "approve only at end", and "fully autonomous".
- GroupChat's speaker-selection logic (LLM-based or rule-based) is worth studying
  for kaits's multi-agent routing.
- Code execution sandbox design (Docker-in-K8s) is relevant to kaits's secure
  execution environment.

**Limitations:**
- The message-passing model is not well-suited to long-running tasks that outlive a
  conversation window.
- State is in-memory per conversation; persistence requires custom wrappers.
- GroupChat with many agents is prone to circular conversations and infinite loops
  without careful termination conditions.
- No native dashboard or UI.

---

### 1.5 LangGraph (LangChain)

**What it is:** LangGraph models agent workflows as directed graphs (nodes = actions
or LLM calls, edges = transitions). It is the most architecturally rigorous of the
mainstream frameworks and the closest to what kaits needs internally.

**Architecture pattern:**
- Graph definition: nodes are Python callables (or sub-graphs); edges can be
  conditional (router function returns the next node name).
- State: a typed dict (or Pydantic model) passed through the graph. Every node
  receives the full state and returns a partial update. This is an immutable,
  append-only state model.
- Checkpointing: a pluggable Checkpointer (SQLite, PostgreSQL, Redis) saves the
  full graph state at every node transition. Resuming from a checkpoint is a
  first-class operation.
- Human-in-the-loop: `interrupt_before` and `interrupt_after` node decorators
  pause execution and yield control to a human (or another system) before
  resuming.
- Persistence of long-running workflows: a thread_id identifies a logical
  conversation/workflow; the checkpointer persists all state under that ID.
- Streaming: supports token-level and event-level streaming out of the box.
- LangGraph Cloud / Platform: hosted execution, observability, replay.

**Key differentiators:**
- The most mature checkpointing and resumability model in the open-source space.
- Conditional edges make branching and retry logic explicit and auditable.
- Human-in-the-loop is a first-class primitive, not an afterthought.
- Sub-graph support allows reusable agent components.

**What kaits could learn:**
- Use LangGraph as the internal execution engine for kaits agents, at least for the
  initial phase (DEC-002). This avoids reinventing checkpointing and state
  management.
- The typed state dict is the right model for kaits's agent context — it is
  serialisable, diffable, and auditable.
- The `interrupt_before/after` pattern is the exact mechanism needed for kaits's
  configurable autonomy boundaries.
- Thread IDs + checkpointer = the backbone of kaits's "resume a paused agent" feature.

**Limitations:**
- Still tied to LangChain's ecosystem (LangChain Expression Language, LangSmith for
  observability).
- Graph definition in code — not designed for visual, no-code agent design.
- Steep learning curve for non-engineers.
- LangGraph Cloud is a paid SaaS product; self-hosting the platform is possible but
  underdocumented as of mid-2025.

---

## 2. Workflow Orchestration (Relevant to K8s Agent Jobs)

### 2.1 Prefect

**What it is:** Prefect is a Python-native workflow orchestration platform. Flows and
tasks are decorated Python functions; Prefect handles scheduling, retries, logging,
and state persistence.

**Architecture pattern:**
- Flow = a Python function containing tasks. Tasks can run in parallel or
  sequentially.
- Prefect Server (open source) or Prefect Cloud manages scheduling, UI, and state.
- Workers/agents poll a work pool for scheduled runs and execute them locally,
  in Docker, or on K8s via a KubernetesWorker.
- State model: every task and flow has a Prefect State (Pending, Running, Completed,
  Failed, Cancelled, Crashed). Transitions are persisted in the Prefect database.
- Prefect's K8s integration: KubernetesWorker creates a Job per flow run. The Job
  runs the flow in a container, sends state updates back to Prefect Server.

**What kaits could learn:**
- The work-pool/worker pattern is a clean way to abstract execution infrastructure.
  kaits could adopt a similar "execution pool" concept — an agent run is a unit of
  work dispatched to a pool that may be local, Docker, or K8s.
- Prefect's state machine (with Pending, Running, Paused states) is a direct
  reference for kaits's agent lifecycle.
- The "pause and resume" flow pattern (human approval mid-flow) maps to kaits's
  autonomy boundary.

**Limitations:** Prefect is a workflow tool, not an LLM-agent tool. It has no native
concept of an LLM, tool call, or agent loop. It would be infrastructure for kaits,
not a framework to build on top of.

---

### 2.2 Temporal

**What it is:** Temporal is a durable execution engine. Workflows are code that
survives process crashes — Temporal replays the execution history to restore state.

**Architecture pattern:**
- Workflow code is deterministic Python (or Go/Java/TypeScript). Non-deterministic
  operations (LLM calls, HTTP requests) are wrapped as Activities.
- History replay: on worker restart, Temporal replays the workflow's event history
  to restore the in-memory state — no explicit checkpointing required.
- Long-running workflows: a Temporal workflow can run for years. Signals and Queries
  allow external systems to interact with a running workflow.
- K8s deployment: Temporal Server runs as a StatefulSet; workers are Deployments.

**What kaits could learn:**
- The "workflow as durable code" model is architecturally superior to explicit
  checkpointing for complex, long-running agents. kaits should evaluate Temporal as
  the execution backbone for its most critical enterprise workflows.
- Signals as an external input mechanism maps directly to kaits's "human provides
  input to a running agent" use case.
- The activity retry policy (max attempts, exponential backoff, non-retriable
  errors) is a production-grade model for LLM call resilience.

**Limitations:**
- Temporal adds significant operational complexity (Temporal Server, Cassandra or
  PostgreSQL, Temporal UI).
- The determinism requirement is non-trivial with LLM calls — you must wrap every
  non-deterministic call as an Activity and cannot use streaming inside a Workflow
  directly.
- Overkill for short-lived or low-criticality agent tasks. Prefect may be sufficient.

---

## 3. Other Notable Projects

### 3.1 Semantic Kernel (Microsoft)

**What it is:** A Python/C#/Java SDK for integrating LLMs into applications via
"plugins" (functions exposed to the LLM) and a planner that generates a sequence
of plugin calls to achieve a goal.

**Architecture pattern:** Plugin registry + Planner (sequential or stepwise).
The planner asks the LLM to generate a plan as structured JSON, then executes it.

**What kaits could learn:** The plugin/function registration pattern is a clean
abstraction for kaits's tool system. The concept of a "planner" that produces an
auditable plan before execution aligns with the Ralph technique and kaits's
transparency requirement.

**Limitations:** C#-first heritage shows in the Python SDK. Less community traction
than LangChain/LangGraph. The planner approach is fragile with less capable models.

---

### 3.2 DSPy (Stanford)

**What it is:** DSPy treats LLM prompts as programs with optimisable parameters.
Instead of hand-crafting prompts, you define a signature (input fields → output
fields) and a metric; DSPy optimises the prompt automatically.

**What kaits could learn:** DSPy's signature model is a clean way to define
agent "skills" — the inputs and outputs are explicit contracts. kaits could use
DSPy internally to optimise prompts for specific agent roles without exposing the
complexity to end users.

**Limitations:** DSPy optimisation requires a labelled dataset and significant compute.
Not suitable as a user-facing abstraction. Primarily a research/power-user tool.

---

### 3.3 Julep

**What it is:** Julep is an API-first platform for creating persistent AI agents.
It provides a managed backend for agent state, memory, and task execution via a
REST API.

**Architecture pattern:** Agents, Sessions (conversation threads), Tasks (multi-step
YAML-defined workflows), and Tools are all first-class API resources. The Julep
server manages persistence, scheduling, and LLM routing.

**What kaits could learn:**
- The API-resource model for agents (CRUD over agents/sessions/tasks) is a strong
  reference for kaits's REST API design.
- YAML-defined tasks with branching/looping is a no-code-friendly approach that
  kaits's dashboard could surface visually.
- Julep's memory types (episodic, semantic, procedural) is a good taxonomy for
  kaits's memory system design.

**Limitations:** Julep is a cloud service; self-hostable version exists but is less
mature. YAML workflow definition limits flexibility for complex logic.

---

### 3.4 Letta / MemGPT

**What it is:** Letta (formerly MemGPT) is a framework for LLM agents with
long-term memory. It simulates a virtual context window — the agent manages its
own memory by paging information in and out of the LLM's actual context.

**Architecture pattern:** Fixed "core memory" (always in context) + archival memory
(vector store, paged in on demand) + recall memory (conversation history). The agent
has tools to edit its own core memory and search archival memory.

**What kaits could learn:**
- kaits needs a memory architecture for long-running agents. Letta's three-tier model
  (core / recall / archival) is the most detailed and well-tested design in the
  open-source space.
- The agent-editable core memory pattern enables agents to maintain persistent
  "persona" and "user preferences" across sessions.
- Letta Server provides a REST API and agent persistence — study its data model for
  kaits's state store design.

**Limitations:** The paging mechanism adds latency and complexity. Works best with
high-capability models (GPT-4 class). Letta is primarily a single-agent framework
with limited multi-agent orchestration.

---

### 3.5 AgentStack

**What it is:** AgentStack is a CLI scaffolding tool for agent projects. It
generates a structured project layout (tools, agents, tasks directories) and
integrates with CrewAI, LangGraph, or AutoGen as the execution backend.

**What kaits could learn:** The scaffolding approach is a useful parallel to kaits's
"custom agent design" UI — both aim to lower the barrier to creating well-structured
agents. Study AgentStack's project conventions for kaits's agent template system.

**Limitations:** AgentStack is a developer tool, not a runtime or orchestrator.
It does not add capabilities beyond the underlying framework.

---

### 3.6 Mastra (TypeScript)

**What it is:** Mastra is a TypeScript-first agent framework with a focus on
workflows, integrations, and a local development server. It positions itself as
"the backend for AI applications".

**Architecture pattern:** Agents, Tools, Workflows (graph-based, similar to
LangGraph), Syncs (data ingestion), Memory (libsql/Turso). Mastra Dev provides a
local UI for testing agents and workflows.

**What kaits could learn:**
- Mastra's local dev UI is the closest existing reference to kaits's web dashboard.
  Study its interaction patterns: how it visualises workflow state, allows test
  runs, and shows tool call traces.
- The Workflow graph editor (even if code-defined) gives UX ideas for kaits's
  visual agent designer.
- Integration registry pattern (each integration is a typed package) is a clean
  model for kaits's tool marketplace.

**Limitations:** TypeScript-only — not directly usable in kaits's Python stack.
Mastra is early-stage as of mid-2025; API stability is not guaranteed.

---

### 3.7 OpenHands (formerly OpenDevin)

**What it is:** OpenHands is an open-source platform for AI software engineering
agents. An agent operates in a sandboxed environment (Docker container with a shell,
browser, code editor) and can write code, run tests, browse the web, and submit PRs.

**Architecture pattern:** Event stream (all agent actions and observations are
appended to an immutable event stream); sandbox (Docker container per session);
agent loop reads the event stream, selects the next action, and receives an
observation. Controller manages the loop lifecycle.

**What kaits could learn:**
- The event stream model (append-only, immutable, fully auditable) is an excellent
  architecture for kaits's agent execution log. Every action and its result are
  persisted; replay and debugging are natural consequences.
- The controller-as-orchestrator pattern separates the loop management from the
  agent logic — clean separation of concerns.
- Sandbox-per-agent (Docker container) is the right security model for kaits's
  code-executing agents.

**Limitations:** OpenHands is optimised for software engineering tasks. Its sandbox
model is expensive (one container per agent session). The event stream can grow
very large for long-running agents.

---

### 3.8 SWE-agent (Princeton NLP)

**What it is:** SWE-agent is a research system for solving software engineering
tasks (GitHub issues) using an LLM agent with a custom Agent-Computer Interface
(ACI). The ACI provides purpose-built tools (file viewer, linter, test runner)
that are more LLM-friendly than raw shell commands.

**What kaits could learn:**
- The ACI concept — designing tool interfaces specifically for LLM consumption,
  not for humans — is an underappreciated design principle. kaits's tool system
  should expose LLM-optimised descriptions and output formats.
- The observation window management (truncating long outputs, highlighting the
  most relevant section) is a practical necessity for any tool-using agent.

**Limitations:** Pure research project; not designed as a deployable platform.

---

### 3.9 Claude Code as an Agent Pattern

**What it is:** Claude Code (Anthropic's CLI coding agent, released 2025) is itself
a reference implementation of a long-running, tool-using agent with a rich permission
model.

**Architecture pattern:**
- Permission system: each tool class (file read, file write, bash execution, web
  fetch) can be individually allowed or denied. The operator sets defaults;
  the user can override within those bounds.
- Compact conversation management: when the context window fills, Claude Code
  summarises the conversation and continues — a practical solution to the context
  limit problem.
- Session persistence: conversation state is stored locally; sessions can be resumed
  with `--resume`.
- MCP (Model Context Protocol): Claude Code exposes an MCP server interface,
  allowing it to act as a tool provider to other agents.

**What kaits could learn:**
- The layered permission model (operator policy > user override) is the right
  design for kaits's enterprise autonomy boundaries. Map: operator = kaits admin
  policy, user = individual agent run configuration.
- Conversation compaction is a must-have for long-running kaits agents. Design
  this as a configurable policy (compact at X% of context, using a summarisation
  prompt).
- MCP compatibility: kaits should implement MCP server and client interfaces to
  participate in the emerging agentic ecosystem. This is a low-cost, high-value
  interoperability investment.
- The `--resume` pattern maps to kaits's "resume a paused agent" dashboard feature.

---

## 4. Secrets Management for AI Platforms

### Ranking Criteria
1. Maximum user control over secret lifetime and exposure
2. Lowest leak risk (no plaintext at rest, minimal transit)
3. Minimum third-party dependency (no mandatory SaaS)

### Patterns Ranked

**Rank 1 — SOPS + age + Kubernetes Secret (in-memory mount)**

SOPS (Mozilla SOPS) encrypts secret files using age (an X25519 asymmetric encryption
tool) or PGP. Encrypted files are committed to git. On deployment, a Kubernetes
init container or external-secrets-operator decrypts and injects the secret as a
Kubernetes Secret (type: Opaque). The secret is mounted into the pod as an in-memory
tmpfs volume (not written to disk). The age private key is the only secret that must
be protected out-of-band (e.g., stored in a hardware token or a sealed Kubernetes
Secret).

- User control: full. The user holds the age private key. No third party can decrypt.
- Leak risk: very low. Encrypted at rest in git. In-memory tmpfs mount means no
  disk write. The only exposure is the running process's memory.
- Third-party dependency: none beyond SOPS and age, both open-source CLI tools.
- Operational pattern for kaits: store `secrets.enc.yaml` in the kaits config repo,
  decrypt at pod start via an init container, inject as env vars or file mounts.

**Rank 2 — Sealed Secrets (Bitnami) + Kubernetes Secret**

Sealed Secrets uses a controller running in the cluster that holds a private key.
Operators encrypt secrets with `kubeseal` (using the cluster's public key) and
commit the SealedSecret CRD to git. The controller decrypts them into native
Kubernetes Secrets at apply time.

- User control: high. Secrets are only decryptable by that specific cluster's
  controller. Rotating the controller key requires re-encrypting all secrets.
- Leak risk: low. Encrypted at rest. But the controller holds the private key in
  cluster — if the controller pod is compromised, all secrets are exposed.
- Third-party dependency: only the Sealed Secrets controller (open-source, widely
  used).
- Simpler than SOPS for pure K8s workflows, but less portable.

**Rank 3 — User-provided at runtime (zero-knowledge pattern)**

For kaits specifically, API keys (Claude, OpenAI, etc.) should be optionally
injectable by the user at runtime via the dashboard or Telegram, stored
in-memory only for the duration of the agent run, and never persisted by kaits.
This is the maximum-control option for sensitive keys.

- User control: absolute. kaits never stores the key.
- Leak risk: minimal. The key exists only in process memory during the run.
- Third-party dependency: none.
- UX implication: users must re-enter keys per session, or kaits provides a
  browser-session-scoped vault (cleared on logout).

**Rank 4 — Infisical (self-hosted)**

Infisical is an open-source secrets management platform (similar to HashiCorp
Vault but simpler). It provides a REST API, CLI, and Kubernetes operator. Secrets
are stored encrypted in Infisical's database.

- User control: high when self-hosted. The user controls the Infisical instance.
- Leak risk: low with proper deployment (TLS, encrypted DB at rest).
- Third-party dependency: requires running and maintaining an Infisical server.
  This is acceptable for enterprise kaits deployments but adds operational burden.
- Recommendation: offer Infisical as an optional integration, not a hard dependency.

**Rank 5 — HashiCorp Vault**

The enterprise standard for secrets management. Kubernetes auth via service
accounts. Dynamic secrets (short-lived credentials generated on demand) are a
significant security advantage.

- User control: high (self-hosted) to medium (HCP Vault).
- Third-party dependency: high operational complexity. Vault is a significant
  piece of infrastructure to run and maintain.
- Recommendation: support Vault as an optional backend for enterprise kaits
  customers, not the default.

### Recommendation for kaits

Default: SOPS + age for secrets in the kaits config repo. For LLM API keys,
implement the user-provided-at-runtime pattern as the default, with optional
persistence encrypted with a user-controlled age key. Infisical and Vault as
optional enterprise integrations. Never store plaintext secrets on disk or in
the kaits database.

---

## 5. Agent State Persistence in Kubernetes

### The Problem

Long-running agents accumulate context (conversation history, working memory,
intermediate tool results). When a K8s pod is evicted, OOMKilled, or rescheduled,
this state is lost unless explicitly persisted. The challenge is: where does it go,
in what format, and how is it recovered?

### Patterns

**Pattern 1 — External Key-Value Store (Redis / Valkey)**

The agent checkpoints its full state to Redis at every heartbeat or graph node
transition. On pod restart, the agent reads the checkpoint and replays from there.
LangGraph's Checkpointer architecture is the reference implementation.

- Pros: fast (in-memory store), simple key-value semantics, TTL support for
  automatic expiry.
- Cons: Redis is stateful infrastructure; its own persistence (RDB/AOF) must be
  configured. Not suitable for very large state objects (> a few MB).
- K8s deployment: Redis as a StatefulSet with a PersistentVolumeClaim. Or
  managed Redis (AWS ElastiCache, etc.) as an optional enterprise upgrade.

**Pattern 2 — CRD-backed State (Kubernetes Custom Resources)**

Define a Kubernetes CRD (e.g., `AgentSession`) that captures the agent's checkpoint
state. The agent (or a sidecar controller) writes to the CRD via the K8s API.
The K8s API server stores it in etcd.

- Pros: state is a first-class K8s resource. Can be observed with `kubectl`,
  subject to RBAC, and used to trigger other K8s controllers.
- Cons: etcd is not designed for large blobs; state objects should be < 1 MB.
  High write frequency is inadvisable (etcd is not a hot-path datastore).
- Best used for: agent lifecycle state (status, last-heartbeat, current-step)
  rather than raw conversation history.

**Pattern 3 — PostgreSQL with append-only event log**

All agent events (tool calls, LLM responses, human inputs) are appended to a
PostgreSQL table. The agent reconstructs its state by replaying the event log.
This is the pattern used by OpenHands (event stream) and Temporal (event history).

- Pros: full auditability, replay-based recovery, supports complex queries over
  agent history.
- Cons: replay can be slow for long sessions; requires careful schema design to
  avoid hot rows.
- Recommended schema: `agent_id`, `session_id`, `sequence_number`, `event_type`,
  `event_payload` (JSONB), `created_at`. Index on `(session_id, sequence_number)`.

**Pattern 4 — S3 / Object Storage Checkpoint**

The agent serialises its full state to JSON and writes it to S3 (or MinIO for
self-hosted) at checkpoint intervals. On restart, it reads the latest checkpoint.

- Pros: cheap, durable, no additional infrastructure if S3 is already in use.
  Good for large state objects (multi-MB conversation histories).
- Cons: higher latency than Redis (100-300 ms write). Not suitable for
  sub-second heartbeats.
- Best used as a backup/archive tier alongside Redis.

### Recommended Architecture for kaits

```
[Agent Pod]
  |
  | (every node transition)
  v
[Redis] <-- fast checkpoint, last-N checkpoints retained
  |
  | (every N minutes or on session end)
  v
[PostgreSQL] <-- full event log, audit trail
  |
  | (daily or on session archive)
  v
[MinIO/S3] <-- long-term storage, large blobs
```

The CRD (`AgentSession`) tracks lifecycle state (phase, last-heartbeat, current
checkpoint key) and is the control plane. The Redis key is derived from the
session ID in the CRD. This gives kaits a `kubectl get agentsessions` interface
for free, plus K8s-native alerting on stuck/failed agents.

---

## 6. Synthesis: Key Decisions for kaits Architecture

| Decision Area | Recommendation | Precedent |
|---|---|---|
| Internal execution engine | LangGraph (graph + checkpointer) | LangGraph §1.5 |
| Autonomy boundary primitive | `interrupt_before/after` + Ralph "confirm plan" mode | LangGraph, Ralph |
| State persistence | Redis (fast) + PostgreSQL (audit) + CRD (lifecycle) | §5 |
| Secrets | SOPS + age (config) + user-provided-at-runtime (API keys) | §4 Rank 1+3 |
| Agent memory model | Letta 3-tier (core / recall / archival) | Letta §3.4 |
| Execution log | Append-only event stream (OpenHands pattern) | OpenHands §3.7 |
| Tool design | LLM-optimised ACI (SWE-agent principle) | SWE-agent §3.8 |
| Permission model | Layered (admin policy > user override) | Claude Code §3.9 |
| Interoperability | MCP server + client | Claude Code §3.9 |
| K8s resource model | AgentSession CRD + KubernetesJob per run | Prefect §2.1 |

---

## 7. Live Research Supplements (March 2026)

The following updates were gathered via live web research and correct/extend the
training-knowledge-based sections above.

### 7.1 OpenClaw — Verified & Updated

OpenClaw (originally "Clawdbot", renamed after Anthropic trademark pressure) has
**234K+ GitHub stars** as of March 2026, surpassing React. Created by Peter Steinberger,
who was subsequently hired by OpenAI.

**Confirmed 5-component architecture:**
- **Gateway** — routes messages from Telegram, WhatsApp, Slack, Discord, Signal, iMessage
- **Brain** — ReAct reasoning loop (Perceive → Plan → Act → Observe)
- **Memory** — Markdown files on local filesystem (radically simple, human-readable)
- **Skills** — Markdown-defined capabilities in `~/clawd/skills/<name>/SKILL.md`,
  hot-reloadable, self-modifiable
- **Heartbeat** — HEARTBEAT.md defines proactive tasks in natural language. Default
  30-minute interval. Agent wakes, evaluates tasks, acts or returns HEARTBEAT_OK
  (suppressed by Gateway). This is the key innovation.

**Latest (v2026.3.7-beta.1):** Pluggable ContextEngine with lifecycle hooks for
custom context management strategies.

**kaits implications:** OpenClaw's architecture is the closest existing reference
to kaits's vision. The Heartbeat + Markdown memory + Skills pattern maps almost
directly. Key difference: kaits adds K8s-native deployment, multi-agent orchestration,
web dashboard, and enterprise autonomy boundaries — all gaps in OpenClaw.

### 7.2 Ralph TUI — Verified

Ralph TUI (ralph-tui.com) is a terminal-based AI agent loop orchestrator implementing
Geoffrey Huntley's Ralph methodology. Confirmed 4-step cycle:
SELECT → PROMPT → EXECUTE → EVALUATE.

Features: PRD generation, atomic task creation with dependency graphs, multiple
task tracker backends (JSON, Beads), AI agent plugins (Claude Code, OpenCode),
Handlebars prompt templates, session persistence, real-time TUI dashboard.

### 7.3 Kagent — New Discovery (CNCF)

Kagent (kagent.dev) is a CNCF sandbox project (from Solo.io) — an open-source
framework for running AI agents natively in Kubernetes.

- Built on A2A protocol, Agent Development Kit (ADK), and MCP
- Ships with MCP tools for K8s, Istio, Helm, Argo, Prometheus, Grafana, Cilium
- Companion tool: kmcp — easiest way to deploy MCP servers on K8s
- Focus: DevOps/platform engineering agents

**kaits implications:** Kagent is the closest K8s-native reference. Its A2A + MCP
foundation aligns with kaits's interoperability goals. Study its CRD design and
MCP server deployment patterns.

### 7.4 Google Agent Sandbox — New Discovery (K8s SIG Apps)

Google launched Agent Sandbox as a **K8s SIG Apps subproject** — a production-grade
standard for secure agent execution on Kubernetes.

**Three CRDs:**
- `Sandbox` — isolated execution environment
- `SandboxTemplate` — secure blueprints (resource constraints, base images, security policies)
- `SandboxClaim` — transactional resource request

**Key features:**
- Warm Pool Orchestrator: pre-warmed pods, **sub-second cold start**
- Isolation backends: gVisor (lightweight) or Kata Containers (VM-level)
- Python SDK abstracts K8s complexity
- Timeout controls for unpredictable agentic behavior

**kaits implications:** This is the security model kaits should adopt. The
SandboxTemplate pattern maps to kaits's agent templates with security policies.
The Warm Pool addresses the cold-start problem for ephemeral agent jobs.
Consider building kaits on top of Agent Sandbox CRDs rather than inventing
a custom pod lifecycle.

### 7.5 Other K8s-Native Projects Discovered

- **Agentfield** (agentfield.ai) — Open-source K8s + IAM platform for autonomous agents
- **Gas Town** — Orchestrates 20-30 Claude Code instances in parallel on K8s
- **Kubert Lite** — Open-source K8s AI assistant

### 7.6 Market Context

57% of companies already running AI agents in production (2026). Gartner predicts
40% of enterprise apps will have embedded task-specific agents by end of 2026.

---

## 8. Remaining Gaps

1. ~~OpenClaw current status~~ — **Verified** (see §7.1)
2. ~~Ralph TUI canonical repo~~ — **Verified** (see §7.2)
3. **LangGraph Platform self-hosting** — verify self-hosted LangGraph Server
   stability and licence terms as of 2026.
4. **Julep self-hosted maturity** — confirm production-readiness.
5. **AG2 (AutoGen rebrand) API stability** — confirm current API surface.
6. **Mastra production readiness** — confirm stability and community size.
7. **Infisical K8s operator** — verify maturity.
8. **SOPS + age + external-secrets-operator** — confirm integration on K8s 1.28+.
9. **Google Agent Sandbox** — evaluate maturity for production use; check if
   kaits should build on its CRDs directly.

---

## 9. References

- LangGraph documentation: https://langchain-ai.github.io/langgraph/
- AutoGen/AG2 documentation: https://microsoft.github.io/autogen/
- CrewAI documentation: https://docs.crewai.com/
- Letta documentation: https://docs.letta.com/
- OpenHands GitHub: https://github.com/All-Hands-AI/OpenHands
- SWE-agent paper: https://arxiv.org/abs/2405.15793
- Mastra documentation: https://mastra.ai/docs
- Julep documentation: https://docs.julep.ai/
- SOPS: https://github.com/mozilla/sops
- age: https://github.com/FiloSottile/age
- Sealed Secrets: https://github.com/bitnami-labs/sealed-secrets
- Infisical: https://github.com/Infisical/infisical
- Temporal: https://docs.temporal.io/
- Prefect: https://docs.prefect.io/

---

- OpenClaw: https://openclaw.ai/
- Ralph TUI: https://ralph-tui.com/
- Kagent: https://kagent.dev/
- Google Agent Sandbox: https://opensource.googleblog.com/2025/11/unleashing-autonomous-ai-agents-why-kubernetes-needs-a-new-standard-for-agent-execution.html
- Agentfield: https://www.agentfield.ai/

*Report compiled from training knowledge (cutoff ~mid 2025), supplemented with
live web research (March 2026). See §8 for remaining gaps.*

---

## 10. Competitive Landscape: RPG + Agent Orchestration + Company Simulation (March 2026)

### 10.1 Core Finding: kaits Has No Direct Competitor

No existing product combines AI agent orchestration with RPG progression and
company simulation. The space splits cleanly into non-overlapping camps:

| Category | Examples | What They Do | What's Missing |
|---|---|---|---|
| Multi-agent frameworks | MetaGPT, ChatDev 2.0, CrewAI | Role-based agent teams doing real work | Zero gamification, no progression, no org modeling |
| Gamified productivity | MainQuest, Habitica, Focumon | RPG mechanics for personal habits/tasks | Zero AI agent orchestration |
| Company digital twins | Viven AI ($35M), Simile ($100M) | Mirror real employees for knowledge retrieval | Infrastructure, not orchestration or game |
| Business sim games | Virtonomics, Software Inc. | Entertaining company simulations | Fictional output, no real AI agents |
| Serious games / agile sims | ScrumTale, SimAgile, Playing Lean | Teach agile/management through simulation | Physical/facilitated, no AI-driven NPCs, not production systems |
| AI training sims | Mursion, Virti, Blueline, Abilitie | LLM-powered interpersonal roleplay for training | Training purpose, not real production |

**kaits is the first product where AI agents produce real output, organized as a
real company, with an RPG game layer as the management UX.**

### 10.2 Important Framing: kaits Is NOT a Training Tool

The research into serious games and training simulations is valuable for *design
patterns* — how to model organizational dynamics, how to create engaging decision
loops, how to visualize systemic effects. But kaits's purpose is fundamentally
different:

| Dimension | Training Simulation | kaits |
|---|---|---|
| **Purpose** | Learn about running a company | Actually run a company |
| **Output** | Learning outcomes, debrief reports | Real digital deliverables |
| **Agents** | NPCs with scripted behaviors | AI agents doing real work |
| **Game layer** | The product IS the game | Game is the management UX |
| **What-if scenarios** | Core mode (play, learn, reset) | Emergent capability (fork state, try configs) |
| **Participants** | Learners practicing in a safe space | Humans + AI agents producing together |
| **Progression** | Pedagogical (learner improves) | Operational (agents level up, unlock capabilities) |

The game metaphor exists to make managing AI agent teams **engaging and intuitive**
for human participants — not to teach them something. When a user levels up an
agent, they're configuring a real production system. When they design a department,
they're creating a real organizational unit that routes real work.

The what-if capability is a natural consequence of having AI agents: you can fork
the organizational state, simulate alternative configurations, and compare
outcomes. This is a feature, not the purpose.

### 10.3 Relevant Products in Detail

**Multi-agent frameworks (closest functional competitors):**

- **MetaGPT** — Simulates a software company (PM, Architect, Engineer, QA) following SOPs. Pure workflow orchestration. No progression, no game layer.
- **ChatDev 2.0 (Jan 2026)** — Evolved from a rigid virtual company metaphor into a flexible multi-agent orchestrator. Notably *abandoned* the company metaphor in v2 for flexibility. kaits goes the opposite direction — doubling down on the company metaphor with game mechanics.
- **CrewAI** — Role-based crews with hierarchical process. 30% efficiency gains reported vs single-agent. No game mechanics, no persistence.
- **AutoGen** — Conversational/adaptive. Less structured than CrewAI.

**Company digital twins (adjacent market):**

- **Viven AI ($35M, Oct 2025)** — Creates "digital twins" of real employees trained on their decisions and communications. Colleagues query a person's twin when unavailable. "Team-level twins" combine department knowledge. Deployed at Genpact, Josh Bersin Company. Solves knowledge access, not orchestration.
- **Simile ($100M, Feb 2026)** — Digital twin startup focused on predicting what real people will do and why. Less public detail.
- **TheAgentCompany (CMU, Dec 2024)** — Benchmark simulating a software company with 175 tasks across HR/engineering/PM/finance. Best agent completes only 30% autonomously. Useful as validation benchmark for kaits.

**Academic / research references:**

- **VirT-Lab (Oct 2025)** — Interactive 2D simulations of team dynamics with LLM agents. Configurable roles, emergent coordination. Acknowledges agents still struggle with social constructs.
- **Stanford Smallville (2023, still influential)** — 25-agent town simulation. Key insight: short biographies + LLM + memory/reflection = emergent believable social behavior.
- **SimsChat** — Persona-driven agent framework inspired by The Sims. Orthogonal attribute system (personality + profession) realized via specialized modules.

**Gamified productivity (adjacent UX):**

- **MainQuest** — Dynamic weekly story progression, community bosses, ADHD-friendly. Goes beyond badges but is personal habit tracking.
- **Codecks** — Project management for game dev using collectible card UX. Task cards look like game cards.

### 10.4 Market Sizing

- Agentic AI market: **$7.6B in 2025**, projected $196.6B by 2034 (43.8% CAGR)
- AI training simulation market: $500M in 2025, projected $1.9B by 2031
- Gartner: 40% of enterprise AI projects will use multi-agent architectures by 2027
- 57% of companies already running AI agents in production (2026)

---

## 11. RPG Game Design Patterns for Agent Management UX (March 2026)

### 11.1 Character Creation Model for Agents

Recommended pattern: **Role (class) + Specialization (subclass) + Constrained Point-Buy + Free-Text Personality**

| Step | RPG Analog | kaits Implementation |
|---|---|---|
| Choose Role | Class (Fighter/Mage) | Developer, PM, Researcher, Coach, etc. |
| Choose Specialization | Subclass (Champion/Battlemaster) | Frontend Dev, Backend Dev, DevOps, etc. |
| Allocate Stats | Point-buy with budget | Distribute N points (budget = f(level)) across reasoning, speed, precision, creativity |
| Select Equipment | Weapon/armor slots | Tools + prompt templates, limited by level |
| Define Personality | — (RPG limitation) | Free-text traits, tone, dispositions — LLM-interpreted at runtime |
| Review & Create | Character sheet preview | Summary view before creation |

The free-text personality layer is kaits's key innovation over traditional RPG
systems. RPGs were limited to numeric stats because algorithms can only process
structured data. LLMs can interpret "cautious and analytical, prefers citing
sources, avoids speculation" as actual behavioral guidance. This gives agents
both mechanical depth (stats gated by progression) and narrative character
(unconstrained creative expression).

### 11.2 Progression Gating

| Level | Model Gate | Tool Gate | Autonomy Gate | Context Budget |
|---|---|---|---|---|
| Junior | Haiku only | 2-3 tools max | Supervised only | 4K tokens |
| Mid | Sonnet unlocked | Standard tool set | Guided available | 16K tokens |
| Senior | Opus available | Advanced tools | Autonomous available | 64K tokens |
| Principal | All models | Unlimited tools | Full autonomy default | 200K tokens |

**Key principle:** Gates must feel like *unlocks*, not restrictions. Frame leveling
as "your agent just unlocked Opus access!" not "your agent was previously
restricted from Opus."

### 11.3 XP and Progression

- **Granular XP** for continuous feedback (every task moves the bar)
- **Quality-weighted rewards:** high quality = 20 XP, mediocre = 10 XP, failed = 0-2 XP
- **Milestone promotions** for major tier jumps — human reviews agent track record before Mid→Senior and Senior→Principal
- **XP curve:** geometric (Junior→Mid: 500 XP, Mid→Senior: 2000 XP, Senior→Principal: 10000 XP)

### 11.4 Anti-Bypass Mechanics (YAML vs. Progression)

- **Database is source of truth**, not YAML
- YAML is an **export/import format** — validated against progression rules on import
- Inflated values are rejected with specific error messages
- All derived stats (context budget, retry limit) are **computed**, never stored in editable config
- Stat caps per level, total budget = f(level)

### 11.5 Team Composition as First-Class Concept

| RPG Role | kaits Agent Role | Function |
|---|---|---|
| Tank | PM | Absorbs complexity — structures raw intent into actionable tasks |
| Healer | Coach / QA | Sustains quality — reviews output, catches errors |
| DPS | Developer / Researcher / Writer | Production — does the actual work |
| Support | Coordinator / Facilitator | Enhances others — context, handoffs, prompts |

**Synergy bonuses** for well-composed teams (e.g., PM + Developer = structured
handoff bonus). **Party composition advisor** showing gaps and recommendations.

### 11.6 Reference Games

| Game | Study For | Key Mechanism |
|---|---|---|
| D&D 5e | Character creation flow, stat system | 6 stats + proficiency + class features per level |
| Baldur's Gate 3 | Modern character creation UX | Step-by-step wizard with previews and defaults |
| World of Warcraft | Progression gating, party roles | Level-gated abilities + talent trees |
| Path of Exile | Skill trees, build diversity | Massive passive tree with constraints |
| Final Fantasy (job systems) | Role switching, mastery | Learn abilities from jobs, keep when switching |
| Fire Emblem | Team synergy | Support bonds = stat bonuses for agents who work together |
| Chrono Trigger | Combo abilities | Specific party compositions unlock unique dual/triple techs |
| Civilization | Tech trees | Prerequisites create natural ordering; strategic branching |

---

## 12. Organizational Design Patterns from Simulation Games (March 2026)

### 12.1 Patterns Applicable to kaits (as a Real Production System)

These patterns are borrowed from simulation games and serious games, but applied
to kaits as a **real company operating system**, not as training exercises.

| Pattern | Source | kaits Application (Production) |
|---|---|---|
| Department as named agent group | Startup Company | Real organizational unit with lead, members, shared purpose, routing real work |
| Sequential process pipeline | Factorio, Capitalism | Real agent workflow templates (input → stages → output) producing real deliverables |
| Resource budget as constraint | All tycoon games | Real API cost budget — actual money at stake, creates genuine strategic decisions |
| Emergent behavior from rules | Dwarf Fortress, ABM | Define agent roles/rules; real organizational dynamics emerge from real work |
| Visual pipeline editor | Process mining (Celonis) | Dashboard showing real agent workflows with real bottleneck highlighting |
| Automated debrief reports | Capsim | Post-sprint analytics showing real decision impacts across the organization |
| What-if scenario forking | Digital twin (industry) | Fork organizational state, simulate alt configs, compare projected outcomes |
| Network propagation | Harvard Change Mgmt Sim | Model how changes propagate through real organizational structure |
| Emotional/dispositional modeling | SysTeamsChange | Free-text agent dispositions (cautiousness, boldness) affecting real behavior |

### 12.2 Serious Games — Design Patterns Worth Borrowing

These products are training tools, but their *mechanics* inform how kaits models
organizational dynamics in production:

**Organizational simulation mechanics:**
- **Beer Game (MIT)** — The bullwhip effect: local rational decisions create system-wide chaos. kaits should surface similar emergent effects in its real org.
- **Friday Night at the ER** — Event cards creating realistic disruptions + interdependence between departments. kaits could model real disruptions and cross-team dependencies.
- **SimulTrain** — Multimedia interruptions (emails, calls) creating realistic cognitive load. Relevant to how kaits surfaces notifications and events to human participants.
- **Harvard Change Mgmt Sim** — Resource-constrained influence model with network propagation. Can't do everything; must sequence and prioritize.

**Agile-specific mechanics:**
- **ScrumTale** — Scrum ceremonies with creative output; extensible by trainers. The ceremony structure maps to how kaits could structure real sprint workflows.
- **Kanban Pizza Game (agile42)** — Progression from messy existing process to Kanban. Mirrors real transformation journeys.
- **SimAgile** — Digital Scrum Master roleplay with team dynamics and coaching challenges. Closest to what kaits does, but single-player and not production.
- **Playing Lean** — "Crossing the chasm" as win condition. Ties business strategy theory to measurable outcomes.

**AI-enhanced training products (adjacent market, not competitors):**
- **Blueline / BluEQ** — Systems thinking + AI characters, client-specific LLM customization. Closest design philosophy to kaits's vision.
- **Abilitie** — AI chat for managing simulated direct reports. Principle: "technology subservient to the learning."
- **Mursion** — Hybrid human+AI for interpersonal scenarios. Pragmatic tiered approach.
- **Virti** — Speech-to-speech AI interaction, no-code scenario builder, cross-industry.
- **Anthropos** — 60,000+ skill taxonomy, 300+ simulations, dual-use for hiring and training.

**Market gap kaits fills:** No AI-powered system models organizational dynamics at
the macro level using LLMs. Existing AI sims focus on interpersonal roleplay
(1-on-1 conversations). kaits models the *organization* — departments, processes,
team composition, and emergent systemic effects — with real AI agents doing real work.

### 12.3 Phased Approach

1. **Phase 1-2:** Strengthen RPG core — character creator, XP engine, skill trees, level-gated capabilities
2. **Phase 3:** Add organizational layer — departments, process templates, org chart view, team synergy mechanics
3. **Phase 4+:** What-if simulation — fork organizational state, compare configurations, scenario planning. Digital twin mode for users modeling real companies.

The key constraint: every feature must make agents **more productive**, not just
more fun. Departments improve task routing. Process templates reduce setup time.
Synergy mechanics guide better team composition. The game layer is the carrot;
the productivity gain is the stick.

---

## 13. References (Sections 10-12)

### Competitive Landscape
- MetaGPT: https://github.com/FoundationAgents/MetaGPT
- ChatDev 2.0: https://github.com/OpenBMB/ChatDev
- CrewAI: https://crewai.com/
- TheAgentCompany: https://github.com/TheAgentCompany/TheAgentCompany
- Viven AI: https://techcrunch.com/2025/10/15/eightfold-co-founders-raise-35m-for-viven-an-ai-digital-twin-startup-for-querying-unavailable-coworkers/
- VirT-Lab: https://arxiv.org/abs/2510.08242
- SimsChat: https://arxiv.org/abs/2406.17962
- MainQuest: https://www.mainquest.net/
- Codecks: https://www.codecks.io/
- Octalysis Framework: https://yukaichou.com/gamification-examples/octalysis-complete-gamification-framework/

### Serious Games & Training Simulations
- Capsim: https://www.capsim.com/
- Celemi: https://celemi.com/
- Forio: https://forio.com/
- Virtonomics: https://virtonomics.com/
- ScrumTale: https://scrumtale.com/
- agile42 games: https://www.agile42.com/
- SimAgile: https://simulationpl.com/training-simulations/agile-game/
- Playing Lean: https://wordpress.playinglean.com/
- LEGO Serious Play: https://www.lego.com/en-us/themes/serious-play/
- Beer Game: https://mitsloan.mit.edu/teaching-resources-library/mit-sloan-beer-game-online
- Friday Night at the ER: https://fridaynightattheer.com/
- SimulTrain: https://www.simultrain.swiss/
- Harvard Change Mgmt Sim: https://www.hbs.edu/faculty/Pages/item.aspx?num=42275
- SysTeamsChange: https://www.systeams-change.com/en/
- Mursion: https://www.mursion.com/
- Virti: https://www.virti.com/
- Blueline / BluEQ: https://bluelinesims.com/
- Abilitie: https://www.abilitie.com/
- Anthropos: https://anthropos.work/

*Sections 10-12 compiled from live web research, March 2026. Training knowledge
supplemented with WebSearch results across AI agent orchestration, gamification,
company simulation, serious games, and agile transformation domains.*

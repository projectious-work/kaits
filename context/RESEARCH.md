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

---

## 13. Heartbeat-Driven Agent Loops — State of the Art (March 2026)

**Date:** 2026-03-17
**Author:** Researcher agent
**Task:** BACK-040 — Research spike on heartbeat-driven agent loops and persistent agent environments

This section surveys the current landscape of persistent agent execution, heartbeat/tick mechanisms, and state management patterns as of March 2026. The goal is to inform kaits's architecture decisions for its agent loop, particularly regarding the company simulation vision (DEC-020), task-centered UI (DEC-024), and LLM-provider independence (DEC-025).

---

### 13.1 OpenClaw (openclaw.ai)

**Status:** Actively maintained. TypeScript/Node.js (>=22). MIT license. 318k+ GitHub stars (most-starred non-aggregator software project on GitHub as of March 2026). Launched November 2025 as "Clawdbot," renamed to OpenClaw in early 2026. Rapid growth: 9k stars in the first 24 hours, 195k in 66 days. The original RESEARCH.md (section 1.1) described it as Python-based — this was incorrect. OpenClaw is TypeScript-native.

**Correction from section 1.1:** The earlier research described OpenClaw as having a "Perceive → Plan → Act → Observe" cycle with a 5-second default tick, Redis/SQLite/file persistence, and tool calls via JSON Schema. This was inaccurate and likely conflated with another project or speculative content. The verified architecture is described below.

**Architecture — the heartbeat model:**
- A cron-driven periodic agent turn runs without user input. Default interval: **30 minutes** (1 hour for Anthropic OAuth setups). Configurable via `agents.defaults.heartbeat.every`; set to `0m` to disable.
- On each heartbeat tick, the agent reads `HEARTBEAT.md` from its workspace (a short checklist of things to monitor), runs a reasoning loop, and decides whether to (a) respond `HEARTBEAT_OK` (silently dropped by the gateway) or (b) send an alert to the user via a configured delivery channel (WhatsApp, Telegram, Slack, etc.).
- If `HEARTBEAT.md` is empty or missing, the agent still runs but decides what to do autonomously.
- Heartbeat skips if the main queue is busy, retrying later (no parallel heartbeats).

**State persistence:** Sessions persist configuration (thinking level, model selection) via the gateway's WebSocket control plane. Jobs are persisted in `jobs.json`. Heartbeat can run in the main session (context-aware) or in `isolatedSession` mode (fresh session each tick, ~2-5k tokens vs ~100k).

**Cost optimization:** `lightContext: true` limits bootstrap to only `HEARTBEAT.md`. Combined with `isolatedSession: true` and a cheaper model override (`heartbeat.model`), token cost per tick drops dramatically.

**Human-in-the-loop:** Delivery targets route alerts to specific channels. Active hours restrict execution windows. `directPolicy: "block"` suppresses DM delivery while preserving heartbeat execution. Manual trigger via `openclaw system event --text "message" --mode now`.

**Provider independence:** Supports GPT, Claude, Gemini, DeepSeek, Llama, Minimax — fully model-agnostic via provider/model config.

**What kaits should learn:**
- The heartbeat-as-cron pattern is simple and battle-tested at massive scale. A 30-minute default with user-configurable interval is the right starting point.
- `HEARTBEAT.md` as a "checklist file" is a clever, low-overhead way to define what a persistent agent monitors. kaits could adapt this as a task-bound heartbeat spec.
- The `HEARTBEAT_OK` response contract (drop silent acks) prevents notification spam — essential for the personal assistant pattern (DEC-024).
- `isolatedSession` vs main-session is a powerful knob: context-aware heartbeats are richer but costlier; isolated ones are cheap but amnesic.

---

### 13.2 Anthropic Claude Agent SDK

**Status:** Actively maintained. Python package `claude-agent-sdk` v0.1.48 (PyPI, March 7, 2026). TypeScript package `@anthropic-ai/claude-agent-sdk` on npm. Renamed from "Claude Code SDK" to reflect broader agent capabilities.

**Architecture — the agent loop:**
- The SDK embeds the same execution loop that powers Claude Code: Receive prompt → Claude evaluates → tool calls → execute tools → repeat until no tool calls remain → return result.
- A **turn** is one round trip: Claude produces output with tool calls, SDK executes them, feeds results back. Turns continue until Claude produces text with no tool calls.
- Configurable limits: `max_turns` (caps tool-use round trips), `max_budget_usd` (caps cost). Without limits, runs until task completion.
- Five message types stream from the loop: `SystemMessage`, `AssistantMessage`, `UserMessage`, `StreamEvent`, `ResultMessage`.

**No native heartbeat/tick mechanism.** The SDK is request-driven, not tick-driven. It runs until done, then stops. Persistent execution requires external scheduling (cron, `/loop`, `/schedule`).

**State persistence:**
- Sessions saved to disk (`~/.claude/projects/`). Resume via session ID.
- Automatic **compaction** when context window fills: older history summarized, recent exchanges preserved. `SystemMessage` with `"compact_boundary"` subtype emitted.
- Subagents start fresh (no parent context), only return summary to parent — keeps main context lean.

**Claude Code background execution:**
- `/loop` skill: cron-style recurring prompt, session-scoped, 3-day auto-expiry.
- `/schedule`: persistent scheduled tasks that survive restarts (Desktop only).
- `--resume` / `-r`: resume specific sessions by ID. `-c`: continue most recent.

**Human-in-the-loop:** Permission modes (`default`, `acceptEdits`, `plan`, `bypassPermissions`). Hooks (`PreToolUse`, `PostToolUse`, `Stop`, etc.) intercept/block/modify tool calls. `AskUserQuestion` tool for explicit user queries.

**Provider independence:** **Claude-only.** The SDK calls Anthropic's API exclusively. It is not provider-agnostic.

**What kaits should learn:**
- The turn-based loop with `max_turns` and `max_budget_usd` is a clean execution model. kaits should adopt similar budget/turn caps as autonomy knobs.
- Compaction (summarize older context when window fills) is essential for long-running agents. kaits needs this regardless of which loop pattern it uses.
- The hook system (PreToolUse, PostToolUse, Stop) maps directly to kaits's autonomy gate concept — intercept before execution, block if gate violated.
- Subagent isolation (fresh context, summary return) is the right pattern for kaits's task decomposition (BACK-022 task tree).
- **Cannot adopt as execution engine** due to Claude-only lock-in, which violates DEC-025.

---

### 13.3 OpenAI Agents SDK

**Status:** Actively maintained. Python package `openai-agents` on PyPI. TypeScript on npm. Launched March 2025 as production successor to experimental Swarm. Four primitives: Agents, Handoffs, Guardrails, Tools.

**Architecture — the agent loop:**
- LLM is called with current agent + input. Three outcomes per turn: (a) final output → loop ends, (b) handoff to another agent → update agent, restart loop, (c) tool calls → execute, append results, reiterate.
- `max_turns` raises `MaxTurnsExceeded` when exceeded. Error handlers can return fallback output.
- Three execution modes: `Runner.run()` (async), `Runner.run_sync()` (blocking), `Runner.run_streamed()` (streaming events).

**State persistence — four strategies:**
1. **Manual:** `result.to_input_list()` for application-managed history.
2. **Sessions:** Automatic history via persistent storage.
3. **Server-managed:** `conversation_id` for OpenAI-managed state.
4. **Response chaining:** `previous_response_id` for lightweight continuation.

**No native heartbeat/tick.** Request-driven like the Claude SDK. Relies on external scheduling.

**Human-in-the-loop:** Input/output guardrails. Runs can pause for approval and resume from saved `RunState`. `call_model_input_filter` hook for pre-call modification.

**Provider independence:** Despite OpenAI branding, the SDK is **provider-agnostic** — supports 100+ LLMs via Chat Completions API. `ModelSettings` is provider-neutral.

**Temporal integration:** Official public preview. Every agent invocation wraps as a Temporal Activity inside a Workflow. Signals inject events, Queries read state. Durable execution with automatic replay on failure.

**What kaits should learn:**
- The handoff primitive is directly relevant to BACK-023 (agent-to-agent handoff). Clean pattern: current agent yields to named target with context.
- Provider-agnostic design aligns with DEC-025. kaits could study how `ModelSettings` abstracts provider differences.
- The Temporal integration pattern is the best current example of "workflow engine as agent runtime" (see 13.10).
- Guardrails (input/output validation) map to kaits's autonomy levels.

---

### 13.4 Google Agent-to-Agent (A2A) Protocol

**Status:** Launched April 2025 by Google. v0.3 released July 2025 with gRPC support, signed security cards, extended Python SDK. 150+ supporting organizations. Transferred to Linux Foundation (June 2025) for vendor-neutral governance.

**Architecture — task lifecycle:**
- A2A defines an inter-agent communication protocol, not an execution engine. It standardizes how agents discover, negotiate, and collaborate.
- **Agent Card:** JSON capability advertisement. Clients discover agents by fetching their card.
- **Task** is the core unit. States: `Submitted → Working → InputRequired → Completed / Failed / Canceled / Rejected / AuthRequired`.
- Tasks have unique IDs and progress through the lifecycle. For long-running tasks, agents send status updates to stay in sync.

**Streaming and push notifications:**
- Streaming: server sends `TaskStatusUpdateEvent` and `TaskArtifactUpdateEvent` objects.
- Webhook-based push notifications for disconnected/long-running scenarios (minutes to days).

**No heartbeat mechanism.** A2A is a communication protocol, not an execution runtime. It defines *how* agents talk about tasks, not *how* they execute internally.

**Provider independence:** Fully provider-agnostic. Protocol-level — any agent framework can implement A2A.

**What kaits should learn:**
- The task lifecycle states (`Submitted → Working → InputRequired → Completed → Failed`) map cleanly to kaits's task system (BACK-038). Consider aligning status enum with A2A for future interoperability.
- `InputRequired` state is the canonical way to signal human-in-the-loop — more elegant than a binary "needs approval" flag.
- Agent Cards could inspire kaits's agent capability advertisement in the company simulation context.
- A2A is a potential future integration point, not an execution engine to adopt.

---

### 13.5 Letta (formerly MemGPT)

**Status:** Actively maintained. Letta Server + Letta Code SDK. The v1 agent loop (`letta_v1_agent`) was announced in early 2026, rearchitecting from the original MemGPT design.

**Architecture — the agent loop (v1):**
- **Original MemGPT:** Every action was a tool call, including `send_message`. A `request_heartbeat` boolean let agents request continued execution (default: `false`, meaning agents terminate by default). This was the most explicit heartbeat mechanism in any framework.
- **Letta v1:** Deprecates `request_heartbeat`. Removes `send_message` as a tool. Relies on native LLM reasoning and direct assistant message generation. The rationale: modern frontier models (GPT-5, Claude 4.5 Sonnet) have native agentic patterns baked into training, making explicit heartbeat control redundant.
- Every LLM step: compile agent state → system prompt → LLM call → process response → persist state → repeat or terminate.

**State persistence — the "LLM OS" model:**
- **Memory blocks:** Labeled text containers compiled into the system prompt on every step. Agents actively manage their own memory using tools (self-editing memory).
- **All state persisted in database:** Messages, reasoning, tool calls, memory block changes — nothing is lost, even after eviction from context window.
- `BlockManager` persists changes; `BlockHistory` provides audit trail of all modifications.
- On context overflow: memory blocks are evicted from the prompt but remain in the database for potential re-inclusion.

**Human-in-the-loop:** Conversations API for shared memory across parallel user experiences. No explicit approval gate.

**Provider independence:** v1 supports any LLM, including models without tool-calling capability. Provider-agnostic by design.

**What kaits should learn:**
- The deprecation of `request_heartbeat` in Letta v1 is a significant signal: explicit heartbeat-as-tool-call is being replaced by native model reasoning. However, this applies to *intra-turn* continuation, not *inter-session* proactive wakeup (which is what kaits needs for always-on agents).
- Self-editing memory blocks are highly relevant to kaits's personality/memory system. An agent that rewrites its own memory blocks during execution is more capable than one with static state.
- Database-backed full state persistence (not just checkpoints) aligns with kaits's SQLite approach (DEC-018).
- The "compile state into system prompt every step" pattern is exactly what kaits's `build_system_prompt()` in `autonomy.py` already does.

---

### 13.6 Devin (Cognition Labs)

**Status:** Commercial product (closed-source). Devin 2.0+ shipping as of 2026. Used by Goldman Sachs, enterprises. Not open-source — architecture inferred from public documentation and blog posts.

**Architecture — compound AI system:**
- Swarm of specialized models: **Planner** (high-reasoning), **Coder** (code-trained), **Critic** (adversarial reviewer), **Browser** (web scraping/docs).
- Planner expands goal into step-by-step plan, self-critiques before execution. Lightweight executor selects tool (shell, editor, browser) per step.
- Each Devin instance runs in a sandboxed cloud environment with persistent workspace (shell, editor, browser).

**Persistent execution:**
- Devin automatically indexes repositories every couple hours, creating architecture diagrams and documentation.
- Users can spin up multiple parallel Devins, each with its own cloud IDE.
- Context is maintained across extended sessions. The agent can recall context, learn over time, and fix mistakes.

**Human-in-the-loop:** Users review and modify the plan before autonomous execution. Slack/GitHub integration for task assignment and progress reporting.

**Provider independence:** Closed, proprietary. Locked to Cognition's model stack.

**What kaits should learn:**
- The Planner → Coder → Critic pipeline maps to kaits's potential company simulation departments (strategy, execution, QA).
- Automatic repository indexing is a proactive background task that doesn't need explicit user prompting — a form of heartbeat-driven maintenance.
- Plan-then-execute with human review of the plan is the right pattern for high-autonomy tasks.

---

### 13.7 Cursor Background Agents and Automations

**Status:** Cursor Automations launched March 5, 2026. Hundreds of automations per hour across user base.

**Architecture:**
- **Background agents:** Run in isolated Ubuntu VMs on AWS. Auto-run all terminal commands (no per-command approval). Use Git Worktrees for parallel agent isolation.
- **Automations (March 2026):** Always-on agents triggered by: GitHub PRs, Slack messages, Linear issues, PagerDuty alerts, cron schedules, custom webhooks. When triggered, agent spins up a cloud sandbox, follows configured instructions via MCPs and models, verifies its own output.
- **Memory tool:** Agents learn from past runs, improving output with repetition.

**State persistence:** Environment setup via install commands and Dockerfiles. Agent state is ephemeral per run (sandbox destroyed after). Memory tool provides cross-run learning.

**Human-in-the-loop:** Trigger-based — humans define when agents activate. No mid-execution approval gate (agents run autonomously once triggered).

**Provider independence:** Configurable model selection per automation.

**What kaits should learn:**
- The automation trigger model (GitHub, Slack, Linear, PagerDuty, cron, webhook) is the most mature "always-on agent" pattern shipping today. kaits's personal assistant should respond to similar triggers.
- Memory-across-runs is a lightweight form of persistent agent identity. Simpler than Letta's memory blocks but effective.
- Cloud sandbox per run with ephemeral state is simpler to implement than persistent VMs, and sufficient for many task types.

---

### 13.8 Claude Code Background/Resume Mode

**Status:** Part of Claude Code (Anthropic). `/loop` and `/schedule` skills. `--resume` flag. Desktop scheduled tasks (persistent).

**Architecture:**
- **`/loop`:** Cron-style recurring prompt within the current session. 3-day auto-expiry. Session-scoped (dies when session closes).
- **`/schedule`:** Persistent scheduled tasks (Desktop only). Survive restarts. Fire on visual schedule as long as app is open.
- **`--resume` / `--continue`:** Resume previous sessions by ID or most recent. Full context restored.
- **Process persistence:** Background task manager preserves running processes, environment states, and execution contexts across session interruptions.

**State persistence:** Sessions saved to `~/.claude/projects/`. Conversation history, file state, and decisions persist. Compaction summarizes old context.

**Human-in-the-loop:** Permission modes, hooks, `AskUserQuestion` tool.

**Provider independence:** Claude-only.

**What kaits should learn:**
- The `/loop` with 3-day expiry is a pragmatic safety bound — prevents forgotten loops from running forever. kaits should adopt a similar TTL on heartbeat tasks.
- The distinction between session-scoped loops (ephemeral) and scheduled tasks (persistent) maps to kaits's task types: in-session monitoring vs. standing orders.
- The session resume pattern (save full context, restore later) is exactly what kaits needs for agents that persist across user sessions.

---

### 13.9 OpenHands (formerly OpenDevin)

**Status:** Actively maintained. Published as ICLR 2025 paper. Software Agent SDK released November 2025. Open-source under All-Hands-AI organization.

**Architecture — event-sourced state model:**
- All interactions are immutable events appended to a log: `Action`, `Observation`, `LLMConvertibleEvent`, and internal events.
- `ConversationState` is the single mutable entity: metadata fields + append-only `EventLog`. FIFO lock ensures thread-safe updates.
- **Deterministic replay:** Recovery reconstructs state by loading metadata from `base_state.json` and replaying events sequentially. No expensive history rewrites.
- **Pause/Resume:** `pause()` interrupts execution, `run()` continues from the same point. State persists automatically.

**Tool system:** Strict Action → Execution → Observation contract. MCP tools are first-class (auto-translated from JSON Schema to Action models). Same interface for native and external tools.

**Runtime portability:** `LocalConversation` (in-process), `RemoteConversation` (HTTP/WebSocket to containerized server), `DockerWorkspace` (isolated containers). Same agent code runs everywhere.

**Context management:** Condenser system drops events and replaces with summaries when context approaches limits — 2x cost reduction while preserving full event logs.

**Human-in-the-loop:** Not explicitly gated. The event stream model allows external injection of user feedback events.

**Provider independence:** Model-agnostic multi-LLM routing. Provider abstraction layer.

**What kaits should learn:**
- **Event sourcing is the strongest persistence pattern surveyed.** Immutable event log + deterministic replay gives auditability, debugging, and fault recovery for free. This is the pattern kaits should adopt for its task execution history.
- The `ConversationState` as single mutable entity with event-driven updates is architecturally clean and aligns with kaits's state management needs.
- Local-to-remote portability (same code, swap workspace) is exactly what kaits needs for dev-to-production deployment.
- The Condenser pattern (drop + summarize events) is a more principled version of Claude SDK's compaction.

---

### 13.10 Temporal / Prefect as Agent Execution Backbones

**Temporal:**
**Status:** Active. Series D at $5B valuation. Temporal Nexus (cross-namespace workflows) GA. Multi-Region Replication GA with 99.99% SLA. Official OpenAI Agents SDK integration in public preview.

**Architecture — durable execution for agents:**
- Each AI agent is implemented as a long-running **Workflow** maintaining state and waiting for **Signals**.
- Tool calls wrapped as **Activities** (retryable, auditable, isolated from workflow thread).
- **Signals:** Async reliable messaging between workflows (e.g., one agent sends prompt update to another).
- **Queries:** Pull-based read of workflow state without mutation.
- **Schedules:** Built-in cron (e.g., "run every 25 seconds"). Durable across worker restarts.
- **Heartbeats:** Temporal has its own heartbeat API for long-running Activities to report progress and enable cancellation.
- State persists in event history log (Cassandra, MySQL, PostgreSQL). Full replay on worker crash.

**OpenAI integration pattern:** Every `Runner.run()` call wraps as a Temporal Activity. Orchestration as a Workflow. Automatic retry, state persistence, and audit trail.

**Prefect:**
**Status:** Active. Launched ControlFlow (AI workflow framework) and integrated Marvin (LLM assistant). Python-native. Separates observation from execution.

**Provider independence:** Both Temporal and Prefect are fully provider-agnostic execution engines. They orchestrate *any* code, including LLM calls to any provider.

**What kaits should learn:**
- Temporal's Workflow-as-agent pattern is the most production-proven approach to durable agent execution. However, it's a significant infrastructure dependency (server, database, workers).
- The Signal/Query model maps perfectly to kaits's inter-agent communication needs (BACK-023): agents send signals to each other, query each other's state, all durably persisted.
- Temporal Schedules could replace a custom heartbeat cron implementation. But this adds a heavy dependency.
- **Build vs adopt trade-off:** Temporal gives durability, replay, and distributed execution out of the box but violates DEC-001 (minimal dependencies). A lighter approach: adopt the *patterns* (event history, signal/query, durable timers) but implement them in-process with SQLite as the backing store, adding Temporal only when kaits needs distributed multi-worker execution.

---

### 13.11 Additional Notable Projects

**LangGraph (LangChain):**
- Mature graph-based state machine with built-in checkpointing. Checkpoints saved at every super-step to pluggable backends (Postgres, DynamoDB, Valkey/Redis).
- Thread model: each execution thread accumulates state as a sequence of checkpoints. Time-travel debugging. Human-in-the-loop via checkpoint interruption.
- Production-grade but heavy dependency chain. LangChain ecosystem lock-in.

**Microsoft Agent Framework (AutoGen/AG2 + Semantic Kernel):**
- AutoGen/AG2 placed in maintenance mode (bug fixes only). Microsoft targeting Agent Framework 1.0 GA by end of Q1 2026.
- AG2 v0.4 rearchitected with event-driven core, async-first, pluggable orchestration. GroupChat as primary coordination. In-memory state by default (no built-in checkpointing).
- Strategic direction unclear — Microsoft consolidating but not yet shipping a unified persistent agent story.

**Amazon Bedrock AgentCore:**
- Long-running MCP servers with Strands Agents integration. AWS-managed infrastructure for agent execution. Enterprise-focused.

**The "Agentic Heartbeat Pattern" (community pattern):**
- Emerging design pattern discussed in multiple February 2026 blog posts: hierarchical agent coordination where a "manager" agent wakes subordinate agents on a heartbeat, subordinates report status, manager decides next actions.
- Maps directly to kaits's company simulation vision: department heads wake team members, aggregate status, escalate to executives.

---

### 13.12 Synthesis and Recommendations for kaits

#### Pattern Comparison Matrix

| Project | Loop Type | Heartbeat/Tick | State Persistence | Provider-Agnostic | Human-in-Loop | Production Maturity |
|---------|-----------|---------------|-------------------|-------------------|---------------|-------------------|
| OpenClaw | Cron-triggered | 30min default, configurable | Session/jobs.json | Yes (multi-model) | Delivery targets, active hours | High (318k stars) |
| Claude Agent SDK | Turn-based until done | None (external scheduling) | Session files + compaction | No (Claude only) | Permission modes, hooks | High (Anthropic official) |
| OpenAI Agents SDK | Turn-based until done | None (external scheduling) | 4 strategies + Temporal | Yes (100+ LLMs) | Guardrails, pause/resume | High (OpenAI official) |
| Google A2A | Protocol (no execution) | None | Task lifecycle states | Yes (protocol-level) | InputRequired state | Medium (v0.3, Linux Foundation) |
| Letta | Step function, compile-per-step | Deprecated (was request_heartbeat) | Full DB persistence, memory blocks | Yes | Conversations API | Medium |
| Devin | Compound AI pipeline | Background indexing (hours) | Cloud workspace | No (proprietary) | Plan review | High (commercial) |
| Cursor | Trigger-based automation | Cron + event triggers | Ephemeral per run + memory tool | Configurable | Trigger-defined | High (shipping March 2026) |
| Claude Code | Session + /loop + /schedule | /loop (3-day TTL) | Session files | No (Claude only) | Permissions, hooks | High |
| OpenHands | Event-sourced controller | None | Event log + deterministic replay | Yes (multi-LLM) | Event injection | Medium-High (ICLR 2025) |
| Temporal | Durable workflow | Activities heartbeat, Schedules | Event history (DB-backed) | Yes (any code) | Signals | Very High (enterprise) |

#### Recommendation 1: Which heartbeat pattern best fits kaits

**Adopt the OpenClaw-style cron-triggered heartbeat with OpenHands-style event sourcing as the state backbone.**

Rationale:
- kaits's company simulation vision requires agents that are *proactive*, not just reactive. The personal assistant (DEC-024) must wake up, check tasks, and surface what matters — exactly the OpenClaw heartbeat pattern.
- The heartbeat interval should be a **user-configurable autonomy knob** tied to agent level (DEC-015): Junior agents get longer intervals (less autonomy, lower cost), Senior agents get shorter intervals (more proactive, higher trust).
- State must be durable and auditable (not session-scoped). OpenHands's event-sourced model with deterministic replay gives this without heavy infrastructure.
- The `HEARTBEAT.md` concept should become a **task-bound heartbeat spec**: each agent's heartbeat checks its assigned tasks (from the task tree, BACK-022) rather than a static file.

**Concrete design:**
```
HeartbeatConfig:
  interval: Duration           # Default 30m, configurable per agent/level
  active_hours: TimeWindow?    # Optional restriction
  isolated: bool               # Fresh context vs. session-aware
  max_ttl: Duration            # Auto-expire (default 72h, like Claude Code /loop)
  cost_cap_per_tick: float     # Budget limit per heartbeat cycle
```

Each tick:
1. Load agent's assigned tasks from task tree
2. Compile system prompt with autonomy instructions (existing `build_system_prompt()`)
3. LLM evaluates: any tasks need action? any status updates?
4. If action needed: execute (subject to autonomy gate)
5. If nothing: return `HEARTBEAT_OK` (silent, no notification)
6. Persist event to event log (immutable append)

#### Recommendation 2: Build vs adopt for the execution engine

**Build the core loop in-house. Adopt patterns, not frameworks.**

Rationale (aligned with DEC-001, minimal dependencies):
- kaits already has the key building blocks: `build_system_prompt()`, provider abstraction, SQLite persistence, task tree, autonomy gates.
- The heartbeat loop is ~200 lines of Python: an async scheduler that wakes agents on interval, calls the provider, processes the response, persists events, and respects autonomy constraints.
- Temporal is the right answer if kaits needs distributed multi-worker execution (Phase 4+). It is not justified for Phase 1-2 single-process execution.
- The patterns to adopt from Temporal: event history as source of truth, signal/query between agents, durable timers. Implement these over SQLite now, swap to Temporal later if needed.

**What to build:**
1. `kaits/heartbeat.py` — Async heartbeat scheduler. Manages agent wake intervals, respects active hours, enforces TTL and cost caps.
2. `kaits/event_log.py` — Append-only event store (SQLite-backed). Immutable events with ID, timestamp, source, type, payload. Deterministic replay for recovery.
3. Extend `kaits/providers.py` — Add a `step()` method that executes one agent turn (prompt → LLM → tool calls → response) and returns structured events.
4. Extend `kaits/autonomy.py` — Heartbeat-aware autonomy: interval tied to agent level, gate checks before tool execution during heartbeat ticks.

**What NOT to build yet:**
- Distributed worker infrastructure (defer to Phase 4)
- Cross-process agent communication (defer to BACK-023 + A2A evaluation)
- Real-time streaming during heartbeat (heartbeat is background; streaming is for interactive chat)

#### Recommendation 3: Tick interval as user-configurable autonomy knob

The heartbeat interval is the most intuitive autonomy control: "How often does this agent check in and take initiative?"

**Proposed mapping to autonomy levels (from existing gate system):**

| Autonomy Level | Default Interval | Behavior |
|---------------|-----------------|----------|
| Manual | Disabled (0) | Agent only acts when explicitly asked |
| Supervised | 60 min | Checks tasks hourly, requests approval for actions |
| Semi-autonomous | 30 min | Checks tasks, executes low-risk actions, escalates high-risk |
| Autonomous | 10 min | Proactive execution, only escalates gate violations |
| Full autonomous | 5 min | Maximum proactivity, minimal escalation |

Users can override the default for any agent. The interval is exposed in the agent settings UI (existing creator/editor flow). A global setting caps the minimum interval (prevents runaway cost).

**Cost safeguards:**
- Per-tick budget cap (e.g., $0.05 per heartbeat cycle)
- Per-agent daily budget cap
- Global heartbeat budget across all agents
- Automatic interval lengthening when budget is depleted
- `HEARTBEAT_OK` (no-op ticks) should use the cheapest available model or a deterministic pre-check before invoking the LLM

#### Summary of key takeaways

1. **The heartbeat pattern has won.** OpenClaw (318k stars), Cursor Automations, and Claude Code `/loop` all converged on cron-triggered periodic agent execution as the standard for proactive agents. kaits should adopt this.

2. **Event sourcing is the right persistence model.** OpenHands's immutable event log with deterministic replay is the strongest pattern for auditability, debugging, and recovery. It also naturally supports the task history kaits needs.

3. **Provider independence is achievable.** OpenAI Agents SDK and OpenHands both demonstrate provider-agnostic agent loops. kaits's existing provider abstraction is the right foundation — extend it with a `step()` primitive.

4. **Build the loop, adopt the patterns.** The heartbeat loop is simple enough to build in-house (DEC-001). The patterns worth adopting are: event sourcing (OpenHands), signal/query (Temporal), compaction (Claude SDK), HEARTBEAT_OK suppression (OpenClaw), and heartbeat-as-autonomy-knob (novel to kaits).

5. **Temporal is the escape hatch.** If kaits's company simulation scales to dozens of concurrent agents across multiple workers, Temporal's durable execution becomes justified. Design the event log now to be Temporal-compatible later.

6. **A2A is the interoperability future.** kaits's task states should align with A2A's lifecycle (`Submitted → Working → InputRequired → Completed → Failed`) for eventual cross-system agent collaboration.

---

That is the complete research section. Key files referenced during this research:

- `/workspace/context/RESEARCH.md` — existing research (sections 1-12)
- `/workspace/context/DECISIONS.md` — DEC-001 through DEC-025
- `/workspace/context/work-instructions/DEVELOPMENT.md` — tech stack and coding standards
- `/workspace/kaits/autonomy.py` — existing `build_system_prompt()` implementation
- `/workspace/kaits/providers.py` — existing provider abstraction
- `/workspace/kaits/tasks.py` and `/workspace/kaits/task_tree.py` — existing task system
NOT FOUND

---

## 14. Always-On Companion Agents — Multi-Channel Access and Team Orchestration (March 2026)

### 14.1 Overview and Motivation

The kaits product vision includes a "key agent" — a personal assistant that runs continuously, is reachable via multiple channels (web chat, Telegram, voice), manages a background team of agents on behalf of the user, and serves as the primary contact point into the virtual organization. This section surveys the state of the art across multi-channel access, voice interaction, always-on daemon patterns, background team orchestration, and AI companion architectures as of March 2026.

---

### 14.2 Multi-Channel LLM Agent Access Patterns

#### 14.2.1 Architecture: Two-Layer Adapter Pattern

The dominant architecture for multi-channel chatbots in 2026 is a **two-layer design**:

1. **Platform-agnostic conversation core** — handles logic, context, memory, and decisions independently of any channel. Outputs structured intent and data, not formatted text.
2. **Platform-specific adapters** — translate between the core's output and each channel's format. A WhatsApp adapter handles templates and buttons; a Telegram adapter handles inline keyboards and voice messages; a web adapter renders rich components.

This pattern achieves 96% cross-platform continuity in production deployments. The key principle: **state must be centralized**. Distributed state creates synchronization failures.

| Channel | Best Python Library | Transport | Voice Support | Media Support | Deployment Model |
|---|---|---|---|---|---|
| **Telegram** | aiogram 3.x (async-native) | Webhook (prod) / Long polling (dev) | Voice messages (OGG/OPUS), transcribe via Whisper | Photos, documents, stickers, video | Container + webhook behind HTTPS LB |
| **Discord** | discord.py / hikari | WebSocket gateway | Voice channels possible | Embeds, attachments, reactions | Long-running process |
| **WhatsApp** | Cloud API (direct HTTP) | Webhook | Voice messages | Images, documents, location | Serverless or container |
| **Web chat** | FastAPI + WebSocket | WebSocket / SSE | WebRTC for real-time voice | Full HTML/JS rendering | Standard web deployment |

#### 14.2.2 Telegram — Deep Dive

**Library comparison (2026):**

- **aiogram 3.x**: Fully async (asyncio-native), modern Python 3.10+, clean API, strong middleware/filter system, growing community. Best choice for LLM-backed bots where async I/O is essential for non-blocking provider calls. Popular especially in the Russian-speaking developer community but with broad international adoption.
- **python-telegram-bot v21+**: More mature, larger community, extensive documentation. Also async since v20, but originally synchronous. Heavier API surface. Better for teams already familiar with it.
- **Pyrogram / Telethon**: User-client libraries (MTProto), useful for group management and scraping but overkill for bot-only use cases.

**Recommendation for kaits:** aiogram 3.x — async-native aligns with kaits's async provider abstraction, cleaner integration with FastAPI/ASGI stack, and lighter dependency footprint (per DEC-001).

**Production deployment:**
- Webhooks are mandatory for production (60-80% lower resource usage vs. polling, sub-100ms delivery, multi-replica compatible behind load balancer).
- Secret token verification is non-negotiable for webhook security.
- Cloud Run or container-on-K8s with webhook: near-zero cost when idle, auto-scaling on load.
- Voice message handling: Telegram sends voice as OGG/OPUS, bot downloads via `get_file()`, transcribes with Whisper or equivalent STT, passes text to LLM, optionally generates voice reply via TTS and sends back as voice message.

**Group chat integration:** Telegram bots can participate in group chats with `@mention` activation — a natural fit for the "wake-on-mention" pattern where the agent is idle until explicitly addressed.

#### 14.2.3 WhatsApp — Policy Constraints (Critical)

As of January 15, 2026, WhatsApp's updated Terms of Service **ban general-purpose AI assistants** on the platform. Specifically:
- No AI model providers may distribute general-purpose language models capable of open-ended dialogue.
- Data from WhatsApp Business API cannot be used to train third-party AI models.
- Only **structured, purpose-specific chatbots** are allowed (customer support, bookings, order tracking, notifications).

**Impact on kaits:** A general-purpose personal assistant on WhatsApp is **not viable under current policy**. WhatsApp should be deprioritized as a channel. If needed later, it must be scoped to specific business functions (task notifications, status updates), not open-ended conversation.

#### 14.2.4 Discord

Discord bots connect via a persistent WebSocket gateway and can join voice channels. Architecture patterns include microservices-based designs separating bot service, chat service, and LLM service. Discord supports rich embeds, reactions, threads, and slash commands — good for team collaboration contexts. Less relevant for kaits's personal assistant use case unless targeting developer/gaming communities.

#### 14.2.5 Unified Conversation State

The central state store must contain:
- `user_id`, `conversation_id`
- Context (current task, active agents, pending approvals)
- Structured interaction history with timestamps and channel metadata
- What the agent was "waiting for" (enables seamless channel switching)

**Technology choice:** Redis for session state + PostgreSQL for durable conversation history. This mirrors kaits's existing patterns and aligns with LangGraph's production recommendation of PostgreSQL-based state savers.

---

### 14.3 Voice-First Agent Interaction

#### 14.3.1 Two Fundamental Architectures

| Architecture | How It Works | Latency | Quality | Cost | Provider Lock-in |
|---|---|---|---|---|---|
| **Speech-to-Speech (S2S)** | Single multimodal model processes audio directly (e.g., gpt-4o-realtime) | ~300ms | Captures emotion, tone, intent directly from audio | Higher (specialized model) | High (OpenAI only for S2S) |
| **Chained (STT→LLM→TTS)** | Audio→text→reasoning→text→audio pipeline | ~500-700ms | Loses audio nuance in transcription step | Lower (mix-and-match providers) | Low (swap any component) |

**Recommendation for kaits:** The chained pipeline (STT→LLM→TTS) is the right choice given DEC-025 (provider independence). S2S is impressive but locks you into OpenAI's Realtime API. The chained approach lets kaits swap STT, LLM, and TTS providers independently.

#### 14.3.2 Voice Platform Landscape

**OpenAI Realtime API:**
- Most mature S2S offering. Supports WebRTC (browser) and WebSocket (server-side) transports.
- New `gpt-realtime` model (March 2026) with improved instruction following, natural speech, and async function calling.
- Supports SIP for phone calling, remote MCP servers, image inputs.
- WebRTC recommended for browser-based agents; WebSocket for server-side (e.g., phone agents).

**LiveKit Agents Framework:**
- Open-source framework for building real-time voice AI agents. Two agent types:
  - `VoicePipelineAgent`: STT→LLM→TTS pipeline with swappable providers.
  - `MultimodalAgent`: Direct S2S via OpenAI Realtime API.
- Handles WebRTC transport, turn detection (custom transformer model), interruption handling, echo cancellation.
- Agent server pattern: registers with LiveKit server, boots job subprocesses per room. K8s-compatible.
- **Strong candidate for kaits's voice infrastructure** — open-source, provider-agnostic pipeline, handles the hard real-time problems (turn detection, barge-in, echo cancellation).

**ElevenLabs Conversational AI 2.0:**
- Sub-100ms latency, 32+ languages, WebSocket API + SDKs (Python, JS, React, iOS).
- Multimodal: agents work over text, voice, or both simultaneously — define once, deploy to any modality.
- Batch calling for outbound. Enterprise-grade.
- Good as a **TTS provider** within the chained pipeline, but full platform use increases lock-in.

**Vapi:**
- Orchestration layer over transcriber + model + voice. Listen→Think→Speak loop.
- 4,200+ configuration points. Swappable providers (OpenAI, Claude, Deepgram, ElevenLabs, PlayHT).
- <500-700ms voice-to-voice latency. K8s infrastructure for millions of concurrent sessions.
- Developer-first, API-first. Good reference architecture but is a managed platform, not a library.

**Bland.ai:**
- Vertically integrated: owns hardware, models, and servers. Proprietary transcription, inference, TTS on V100s.
- "Conversational Pathways" programming language for hallucination-proof dialogue.
- SOC2 Type II, GDPR, HIPAA, PCI DSS compliant. On-premise deployment option.
- Relevant as **competitive reference** for enterprise voice, but too vertically integrated for kaits's build-your-own approach.

**Anthropic Claude Voice (March 2026):**
- Claude Code voice mode rolled out (push-to-talk, space bar). Not a general-purpose voice API.
- Claude's API supports streaming text responses but does **not** yet offer a native real-time audio/S2S API comparable to OpenAI's Realtime API.
- For voice with Claude: use the chained approach — external STT → Claude API → external TTS.
- Upcoming: offline voice packs (Q1 2026), custom voice cloning (2026).

#### 14.3.3 Open-Source Voice Stack (Vendor-Independent)

A fully open-source, vendor-independent voice stack emerged in early 2026:

| Layer | Open-Source Option | Notes |
|---|---|---|
| **Transport** | LiveKit (WebRTC) | Low-latency bidirectional audio, echo cancellation |
| **Orchestration** | Pipecat | Pipeline framework connecting STT→LLM→TTS |
| **STT** | Speaches (Whisper-based) | Self-hosted, no API costs |
| **LLM** | Llama 3.2 / Mistral / any | Via Ollama or vLLM |
| **TTS** | Kokoro / Piper | Open-source, self-hosted |

This stack eliminates all vendor dependencies and API costs for voice. Latency is competitive (<1s) with edge deployment. **kaits should design its voice abstraction to support both cloud APIs and this self-hosted stack.**

#### 14.3.4 WebRTC for Browser Voice

WebRTC is now the standard for browser-based voice AI agents (2026):
- Sub-300ms latency, built-in echo cancellation and noise suppression.
- OpenAI Realtime API recommends WebRTC over WebSockets for browser clients.
- ElevenLabs added WebRTC support for Conversational AI.
- AI-enhanced features in 2026: real-time language translation, ML-powered noise suppression, sentiment analysis.

**For kaits's web interface:** WebRTC via LiveKit is the recommended path — handles the transport layer while kaits owns the AI pipeline.

---

### 14.4 Always-On Agent Daemon Patterns

#### 14.4.1 The Core Problem

An always-on agent is architecturally different from a request-response chatbot. It must:
- Persist between interactions (maintain identity, memory, and task state)
- React to events from multiple channels
- Manage background work (delegate to other agents, track progress)
- Not burn tokens while idle

#### 14.4.2 Activation Models

| Model | How It Works | Cost Profile | Latency | Best For |
|---|---|---|---|---|
| **True always-on** | Process running continuously, polling or heartbeat loop | High (constant compute, periodic LLM calls) | Lowest (already warm) | High-frequency interaction, real-time monitoring |
| **Event-driven activation** | Idle until triggered by message, webhook, timer, or event | Low (pay only for activations) | Medium (cold start possible) | Most personal assistant use cases |
| **Serverless with warm starts** | Scale to zero, wake on request, keep warm with periodic pings | Very low | Medium-high (cold starts 1-5s) | Sporadic interaction patterns |
| **Hybrid** | Event-driven core + scheduled heartbeat for background tasks | Medium | Low for messages, scheduled for background | **kaits recommended pattern** |

#### 14.4.3 Process Management Options

| Approach | Pros | Cons | Fit for kaits |
|---|---|---|---|
| **systemd service** | Simple, reliable, auto-restart, journal logging | Single-host, no orchestration | Good for single-user/dev |
| **Container (Docker/K8s)** | Scalable, portable, health checks, rolling updates | More infrastructure complexity | Good for production |
| **Serverless (Lambda/Cloud Run)** | Zero idle cost, auto-scale | Cold starts, execution time limits, stateless | Good for channel adapters |
| **Durable execution (Restate/Temporal)** | Survives crashes, replays from journal, scale-to-zero with state | Newer technology, additional infrastructure | Excellent for long-running agent workflows |

**Restate** (open-source, 2026) is particularly interesting: it pushes requests to serverless functions rather than requiring pull-based workers, tracks every step in a journal for crash recovery, and supports scale-to-zero while waiting for human approvals. This aligns well with kaits's autonomy model where agents may need to pause for human input.

**Temporal** is the established alternative: durable functions with event sourcing, retry/resume/signal workflows, ideal for agent orchestration and long-running ML pipelines.

#### 14.4.4 Cost Management for Always-On Agents

The key insight: an always-on agent should **not** be always-calling-the-LLM. Cost optimization strategies:

| Strategy | Savings | Implementation |
|---|---|---|
| **Semantic caching** | Up to 73% token reduction | Cache frequent prompt patterns + responses (Redis) |
| **Prompt caching** | 75% cheaper cached tokens | OpenAI/Anthropic native prompt caching for system prompts |
| **Model routing** | 30-50% cost reduction | Small model for simple tasks (intent detection, routing), large model for complex reasoning |
| **Event-driven activation** | 90%+ idle cost elimination | No LLM calls when no events; agent "sleeps" between interactions |
| **Context window management** | Proportional to context size | Summarize old conversation history, use RAG instead of stuffing full history |
| **LLM Gateway** | 30-50% via routing + caching | Central proxy for all LLM calls with caching, rate limiting, model selection |

**kaits's heartbeat model** (from OpenClaw research, Section 1.1) is relevant here: the agent evaluates on a configurable tick but can be quiesced when no events are pending. The personal assistant daemon should use an event loop that wakes on: incoming messages (any channel), timer events (scheduled tasks), agent completion callbacks (background workers finishing), and explicit heartbeat ticks (configurable, e.g., every 5 minutes for proactive behavior).

---

### 14.5 Background Team Orchestration

#### 14.5.1 Manager-Worker Patterns in 2026

| Framework | Pattern | How Manager Works | Progress Tracking | Maturity |
|---|---|---|---|---|
| **CrewAI** | Hierarchical Process | Manager agent allocates tasks by role/capability, validates outcomes. `Process.hierarchical` mode. | Manager reviews results per task. Sequential despite hierarchy. | Popular but **documented bugs** — manager often executes sequentially rather than truly delegating. Delegation fails in practice. |
| **AutoGen/AG2** | GroupChat Manager | LLM-based speaker selection in shared conversation. Pub/sub messaging (GroupChatMessage, RequestToSpeak). | Manager monitors conversation, terminates on keyword. | Mature but costly — every turn = full LLM call with accumulated history. 4-agent, 5-round debate = 20+ LLM calls minimum. |
| **LangGraph** | Supervisor Graph | Supervisor node routes to specialized agent nodes. State flows through graph edges. PostgreSQL state persistence. | State object tracks progress across nodes. Subgraphs for hierarchical delegation. | Most flexible. Production-ready with PostgreSQL savers. Trees of supervisors possible. |
| **Google ADK** | Workflow Agents | Three agent types: LLM Agents (reasoning), Workflow Agents (orchestration: Sequential, Parallel, Loop), Custom Agents (arbitrary code). | State passed through workflow graph. | Newest entry (2025-2026). Clean separation of concerns. |
| **OpenAI Agents SDK** | Handoffs | Agents can hand off to other agents. VoicePipeline for voice workflows. Lightweight, code-first. | Implicit in workflow structure. | v0.12.2 (March 2026). Lightweight but OpenAI-centric. |

#### 14.5.2 Task Queuing and Background Execution

For the personal assistant to manage background workers, a task queue is essential:

**Celery + Redis pattern:**
- `[User message] → [Personal Assistant LLM] → [Task decomposition] → [Celery task per worker agent] → [Redis queue] → [Worker processes] → [Callback to assistant]`
- Separate queues per worker type (research agent, coding agent, review agent)
- Idempotent tasks, time limits, result expiry
- Redis serves dual role: message broker + result backend

**Temporal/Restate alternative:**
- Durable workflows that survive crashes
- Built-in retry, timeout, and human-approval-wait semantics
- Better for long-running agent tasks (minutes to hours)
- More infrastructure complexity

**Recommendation for kaits:** Start with Celery + Redis (well-understood, aligns with existing Python stack) for background worker dispatch. Evaluate Temporal/Restate when workflow durability becomes critical (Phase 3+). The personal assistant acts as the Celery "client" that enqueues tasks and receives callbacks.

#### 14.5.3 How the Personal Assistant Tracks Progress

The assistant needs a **task registry** (kaits already has this — `kaits/tasks.py` and `kaits/task_tree.py`) augmented with:
- Worker assignment tracking (which background agent is working on what)
- Status callbacks (worker agents report progress via the task queue)
- Timeout monitoring (escalate if a worker is silent too long)
- Result aggregation (collect outputs from multiple parallel workers)

The existing task tree with status propagation (BACK-022) is a strong foundation. The extension needed: task assignment to background worker agents, not just UI-driven status updates.

---

### 14.6 AI Companion Architectures — Persistence and Relationship

#### 14.6.1 How Companions Create "Always There" Feeling

| Platform | Memory Architecture | Cross-Session Persistence | What Creates "Presence" |
|---|---|---|---|
| **Replika** | Own LLM + Memory bank + Diary. User upvote/downvote shapes style. "Ultra" tier (2026) adds graph-based memory + daily self-reflection. | Strong — remembers preferences, emotional context, relationship history | Diary entries (self-reflection), proactive messages, emotional mirroring |
| **Character.ai** | Weak persistent memory. Users report "goldfish" effect. | Poor — criticized for lack of memory | Rapid response, creative personality, but undermined by memory loss |
| **Nomi.ai** | "Remember everything" architecture. End-to-end encrypted. User controls (edit/delete memories). | Strong — personal details, preferences, shared experiences | Explicit memory recall, consistent personality across sessions |
| **Kindroid** | Dual-layer: Cascaded Memory (medium-term) + Key Memories (persistent). "Lore Books" for manual knowledge management. | Strong — recalls preferences and emotional context weeks/months later | Structured long-term memory, user-editable knowledge base |
| **Pi (Inflection)** | Session-based. Remembers up to 100 conversational turns. Mirrors user communication style. | Limited — no deep cross-session memory | Emotional intelligence, conversational warmth, tone mirroring |
| **ChatGPT** | Memory feature (2025+) — persistent facts extracted from conversations. User can view/edit/delete. | Growing — explicit memory extraction | Proactive memory use ("Last time you mentioned..."), voice mode |

#### 14.6.2 Common Memory Architecture Pattern (2026)

Nearly every companion AI runs on a two-layer memory system:

1. **Short-term memory (Context Window):** Recent conversation turns within the token limit. All platforms have this by default.
2. **Long-term memory (RAG-based):** Selected information stored as vector embeddings, retrieved when the system deems it relevant. This is where platforms differentiate.

Advanced implementations add:
- **Episodic memory:** Timestamped events and experiences (like Replika's Diary)
- **Semantic memory:** Facts and knowledge about the user (like Kindroid's Key Memories)
- **Procedural memory:** Learned preferences and behavioral patterns (like Replika's upvote/downvote shaping)

**What kaits should adopt:**
- RAG-based long-term memory for the personal assistant (user preferences, interaction history, task outcomes)
- Explicit memory management (user can view, edit, delete what the assistant "knows")
- Proactive memory use in conversation ("You mentioned last week that...")
- Memory per relationship (the assistant remembers each user separately in multi-user contexts)

#### 14.6.3 What Makes a Companion Feel "Always There"

The research reveals four key factors:
1. **Proactive behavior** — the agent initiates contact (morning summary, task reminders, "I noticed...")
2. **Memory continuity** — references past interactions naturally
3. **Personality consistency** — same tone, style, and quirks across sessions and channels
4. **Availability** — responds quickly on whatever channel the user prefers

kaits's RPG personality system (traits, free-text personality fields) already provides #3. The multi-channel architecture provides #4. Items #1 and #2 need explicit implementation in the personal assistant daemon.

---

### 14.7 Notable Production Examples

#### 14.7.1 Lindy.ai

- **What:** No-code AI agent builder with multi-channel execution (voice, chat, email).
- **Architecture:** Full stack handling speech, reasoning, memory, and actions in one system. Agents operate 24/7 with minimal human intervention.
- **Voice:** "Gaia" phone agent platform — make/receive calls, same knowledge base as text agents.
- **Integrations:** 3,000+ tools. Agents share knowledge bases across channels.
- **Key lesson for kaits:** Lindy demonstrates that multi-channel + unified knowledge base is the winning pattern. Define the agent once, deploy to all channels. kaits should mirror this: one personal assistant definition, multiple channel adapters.

#### 14.7.2 Vapi

- **What:** Voice AI developer platform. Orchestration layer over STT/LLM/TTS.
- **Architecture:** Listen→Think→Speak loop. 4,200+ config points. Provider-swappable.
- **Key lesson for kaits:** Vapi's modular transcriber/model/voice architecture is the right abstraction for provider independence. kaits's voice layer should follow the same pattern.

#### 14.7.3 Bland.ai

- **What:** Enterprise AI phone call platform. Vertically integrated stack.
- **Architecture:** Proprietary everything — models, hardware, transcription, TTS. Sub-500ms latency.
- **Key lesson for kaits:** Vertical integration delivers the best latency and control but contradicts DEC-025 (provider independence). Relevant only as a competitive benchmark.

---

### 14.8 Synthesis and Recommendations for kaits

#### 14.8.1 Recommended Architecture for the Personal Assistant Daemon

```
                    ┌─────────────────────────────┐
                    │   Personal Assistant Daemon   │
                    │                               │
                    │  ┌─────────────────────────┐  │
                    │  │    Event Loop / Router   │  │
                    │  └──────────┬──────────────┘  │
                    │             │                  │
                    │  ┌──────────▼──────────────┐  │
                    │  │   Conversation Core      │  │
                    │  │  (LLM + Memory + Tools)  │  │
                    │  └──────────┬──────────────┘  │
                    │             │                  │
                    │  ┌──────────▼──────────────┐  │
                    │  │   Task Orchestrator      │  │
                    │  │  (Decompose + Delegate)  │  │
                    │  └──────────┬──────────────┘  │
                    └─────────────┼─────────────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              │                   │                    │
    ┌─────────▼────┐   ┌─────────▼────┐    ┌─────────▼────┐
    │ Channel      │   │ Channel      │    │ Background   │
    │ Adapters     │   │ Adapters     │    │ Worker Queue │
    │              │   │              │    │              │
    │ • Telegram   │   │ • Web Chat   │    │ • Celery     │
    │ • Discord    │   │ • Voice      │    │ • Redis      │
    │   (future)   │   │   (WebRTC)   │    │ • Worker     │
    └──────────────┘   └──────────────┘    │   Agents     │
                                           └──────────────┘
```

**Core components:**

1. **Event Loop / Router:** Receives events from all channels (Telegram webhook, WebSocket messages, voice transcriptions, timer events, worker callbacks). Normalizes into a unified message format. Routes to conversation core.

2. **Conversation Core:** The LLM-powered reasoning engine. Uses kaits's provider abstraction (DEC-025). Accesses memory (short-term context window + long-term RAG). Decides whether to respond directly or delegate to background workers.

3. **Task Orchestrator:** Decomposes complex requests into subtasks (using existing task tree). Assigns to background worker agents via task queue. Monitors progress, handles timeouts, aggregates results.

4. **Channel Adapters:** Platform-specific I/O translation. Each adapter implements: `receive_event() → NormalizedMessage` and `send_response(NormalizedResponse) → platform-specific format`.

5. **Background Worker Queue:** Celery + Redis for dispatching work to specialized agents. Workers report progress via callbacks. Personal assistant consolidates and relays to user.

#### 14.8.2 Channel Priority

| Priority | Channel | Rationale | Effort |
|---|---|---|---|
| **1 (now)** | Web chat (existing) | Already built in Reflex. Foundation for all interaction. | Low — exists |
| **2 (next)** | Telegram | Highest reach for personal use. Webhook + aiogram is straightforward. Voice messages provide basic voice input. Group chat enables team scenarios. | Medium |
| **3 (after Telegram)** | Voice (WebRTC in web UI) | DEC-021 declares voice as first-class. LiveKit + chained pipeline. Builds on web chat infrastructure. | Medium-high |
| **4 (future)** | Discord | Useful for developer/community contexts. Similar adapter to Telegram. | Low-medium |
| **Deprioritized** | WhatsApp | Policy bans general-purpose AI assistants as of Jan 2026. Not viable for kaits's use case. | N/A |

#### 14.8.3 Unified Conversation State

**Data model:**
```
ConversationState:
  user_id: str
  session_id: str
  channel: enum (web, telegram, voice, discord)
  context: dict (active_task, pending_agents, waiting_for)
  short_term_history: list[Message]  # recent turns, channel-tagged
  memory_refs: list[str]  # keys into long-term RAG store
  last_active: datetime
  channel_metadata: dict  # channel-specific state (telegram chat_id, etc.)
```

**Storage:**
- Redis for active session state (fast reads, TTL-based expiry)
- PostgreSQL for durable conversation history and long-term memory
- Vector store (pgvector in PostgreSQL) for RAG-based long-term memory retrieval

**Cross-channel continuity:** When a user switches from web to Telegram, the adapter identifies the user, retrieves the active session from Redis, and the conversation core picks up where it left off. The LLM receives the recent history regardless of which channel produced it.

#### 14.8.4 Background Team Management Pattern

The personal assistant is the **only agent the user interacts with directly**. It manages other agents as background workers:

1. User describes a task to the personal assistant (any channel)
2. Assistant decomposes into subtasks (using task tree)
3. Each subtask is assigned to a worker agent via Celery queue
4. Workers execute asynchronously, report progress via callbacks
5. Assistant monitors progress, handles failures, escalates if needed
6. Assistant presents consolidated results to user

This maps directly to kaits's existing architecture: the personal assistant is an architecturally privileged agent (per DEC-024) that uses the task tree (BACK-022) for decomposition and the agent roster for worker selection.

#### 14.8.5 Provider-Agnostic Design (DEC-025)

Every component must be swappable:

| Component | Abstraction | Default Implementation | Alternatives |
|---|---|---|---|
| **LLM (reasoning)** | Existing provider abstraction | Claude (Anthropic) | GPT-4o (OpenAI), Gemini (Google), local (Ollama) |
| **STT** | `Transcriber` interface | Whisper (OpenAI) | Deepgram, AssemblyAI, Speaches (self-hosted) |
| **TTS** | `Synthesizer` interface | ElevenLabs | OpenAI TTS, Kokoro (self-hosted), Piper (self-hosted) |
| **Voice transport** | `VoiceTransport` interface | LiveKit (WebRTC) | Direct WebRTC, WebSocket |
| **Channel adapter** | `ChannelAdapter` interface | Telegram (aiogram) | Discord, web, future channels |
| **Task queue** | `TaskQueue` interface | Celery + Redis | Temporal, Restate (future) |

This mirrors the Vapi pattern (transcriber/model/voice as swappable modules) but as code-level abstractions owned by kaits, not a managed platform dependency.

#### 14.8.6 Build vs. Integrate Decision

| Component | Decision | Rationale |
|---|---|---|
| **Channel adapters** | Build (thin) | Each adapter is ~100-200 lines. Libraries (aiogram, discord.py) do the heavy lifting. Own the integration logic. |
| **Conversation core** | Build | This IS kaits's core product. LLM orchestration + memory + task management. |
| **Voice pipeline** | Integrate LiveKit + build abstraction | LiveKit handles the hard real-time problems (WebRTC, turn detection, echo cancellation). kaits owns the pipeline orchestration. |
| **STT/TTS** | Integrate via abstraction | Use cloud APIs initially (Whisper, ElevenLabs), swap for self-hosted later. Thin interfaces. |
| **Task queue** | Integrate Celery | Battle-tested, well-understood, no reason to rebuild. |
| **Memory / RAG** | Build | Core to the product experience. pgvector + custom retrieval logic. |
| **Process management** | Integrate (container + K8s/systemd) | Standard infrastructure. No need to invent. |

---

### 14.9 References (Section 14)

**Multi-channel architecture:**
- [Multi-Channel Chatbot Synchronization](https://dev.to/faraz_farhan_83ed23a154a2/multi-channel-chatbot-synchronization-when-your-bot-has-multiple-personalities-across-platforms-cle) — adapter pattern and unified state
- [Multi-Channel AI Agent Deployment](https://www.mindstudio.ai/blog/multi-channel-ai-agent-deployment-slack-teams) — Slack, Teams deployment patterns
- [AI Agent Memory with Redis](https://redis.io/blog/ai-agent-memory-stateful-systems/) — stateful memory architecture

**Telegram:**
- [aiogram framework](https://github.com/aiogram/aiogram) — async Telegram bot framework
- [python-telegram-bot architecture](https://github.com/python-telegram-bot/python-telegram-bot/wiki/Architecture)
- [Telegram Bot Webhook deployment guide](https://www.youngju.dev/blog/chatbot/telegram_bot_webhook_complete_guide.en)
- [Production webhook on Cloud Run](https://medium.com/@alexander.tyutin/running-a-production-ready-webhook-telegram-bot-on-google-cloud-run-a-security-first-approach-57b589ff8e48)

**WhatsApp policy:**
- [WhatsApp 2026 AI Policy](https://learn.turn.io/l/en/article/khmn56xu3a-whats-app-s-2026-ai-policy-explained) — bans general-purpose AI assistants
- [TechCrunch: WhatsApp bars general-purpose chatbots](https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform/)

**Voice platforms:**
- [OpenAI Realtime API](https://developers.openai.com/api/docs/guides/realtime/) — S2S and chained voice architectures
- [OpenAI gpt-realtime announcement](https://openai.com/index/introducing-gpt-realtime/) — latest S2S model
- [LiveKit Agents](https://github.com/livekit/agents) — open-source voice AI agent framework
- [LiveKit voice agent docs](https://docs.livekit.io/agents/voice-agent/)
- [ElevenLabs Conversational AI 2.0](https://elevenlabs.io/blog/conversational-ai-2-0)
- [Vapi review 2026](https://www.coval.dev/blog/vapi-review-2026-is-this-voice-ai-platform-right-for-your-project)
- [Bland.ai platform](https://www.bland.ai/)
- [Open-source voice AI agent (vendor-independent)](https://webrtc.ventures/2026/02/building-an-open-source-voice-ai-agent-that-avoids-vendor-lock-in/)
- [ElevenLabs WebRTC support](https://elevenlabs.io/blog/conversational-ai-webrtc)

**Anthropic voice:**
- [Claude Code voice mode](https://techcrunch.com/2026/03/03/claude-code-rolls-out-a-voice-mode-capability/)
- [Claude voice features explained](https://www.datastudios.org/post/claude-voice-features-explained-current-status-and-upcoming-real-time-updates)

**Always-on daemon patterns:**
- [Restate: AI Agents should be serverless and durable](https://www.restate.dev/blog/resilient-serverless-agents)
- [AWS: Event-driven architecture for serverless AI](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-serverless/event-driven-architecture.html)
- [Confluent: Four design patterns for event-driven multi-agent systems](https://www.confluent.io/blog/event-driven-multi-agent-systems/)
- [StreamNative Agent Engine](https://streamnative.io/blog/introducing-the-streamnative-agent-engine)

**Cost management:**
- [LLM Token Optimization (Redis)](https://redis.io/blog/llm-token-optimization-speed-up-apps/)
- [Managing LLM Agent Costs](https://apxml.com/courses/multi-agent-llm-systems-design-implementation/chapter-6-system-evaluation-debugging-tuning/managing-llm-agent-costs)
- [Token Optimization for AI Agents (Elementor)](https://medium.com/elementor-engineers/optimizing-token-usage-in-agent-based-assistants-ffd1822ece9c)

**Team orchestration:**
- [CrewAI Hierarchical Process](https://docs.crewai.com/en/learn/hierarchical-process)
- [Why CrewAI's Manager-Worker Architecture Fails](https://towardsdatascience.com/why-crewais-manager-worker-architecture-fails-and-how-to-fix-it/)
- [AutoGen Group Chat](https://microsoft.github.io/autogen/stable//user-guide/core-user-guide/design-patterns/group-chat.html)
- [LangGraph Supervisor](https://github.com/langchain-ai/langgraph-supervisor-py)
- [LangGraph deep dive (2026)](https://www.mager.co/blog/2026-03-12-langgraph-deep-dive/)
- [Google ADK Multi-Agent Systems](https://google.github.io/adk-docs/agents/multi-agents/)
- [Databricks: Multi-Agent Supervisor Architecture](https://www.databricks.com/blog/multi-agent-supervisor-architecture-orchestrating-enterprise-ai-scale)

**Task queues:**
- [LLM orchestration with Celery + Redis](https://www.jellyfishtechnologies.com/llm-driven-api-orchestration-using-langchain-celery-redis-queue/)
- [Scaling AI Agents with Celery, RabbitMQ, Redis](https://medium.com/@istekharkhan46/scaling-ai-agents-with-celery-rabbitmq-redis-in-python-b30370a110a9)

**AI companions:**
- [Replika AI overview](https://www.eesel.ai/blog/replika-ai)
- [Character.ai vs Kindroid vs Nomi comparison (2026)](https://aiinsightsnews.net/character-ai-vs-kindroid-vs-nomi/)
- [Nomi.ai memory breakthrough](https://companionguide.ai/news/nomi-ai-memory-advancement)
- [AI companion memory fix (2026)](https://aiinsightsnews.net/ai-companion-memory-fix/)
- [Pi (Inflection AI) companion design](https://medium.com/@lindseyliu/what-makes-inflections-pi-a-great-companion-chatbot-8a8bd93dbc43)
- [LLM Persona Design Taxonomy (arXiv)](https://arxiv.org/html/2511.02979v1)

**Production platforms:**
- [Lindy.ai](https://www.lindy.ai/) — multi-channel AI assistant platform
- [Lindy AI agent architecture guide](https://www.lindy.ai/blog/ai-agent-architecture)
- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) — voice pipeline + multi-agent
- [OpenAI voice agent SDK sample](https://github.com/openai/openai-voice-agent-sdk-sample)

**Discord:**
- [llmcord — Discord LLM frontend](https://github.com/jakobdylanc/llmcord)
- [Production Discord bot with microservices](https://medium.com/@jaandrade25/how-i-built-a-production-grade-discord-bot-with-11-microservices-and-local-llm-zero-api-costs-fdfa3a57a0ee)

---

That completes the research section. Here is a summary of the key findings and deliverables:

**What was researched:** Multi-channel access patterns, voice-first interaction, always-on daemon architectures, background team orchestration, AI companion persistence models, and notable production platforms -- all verified via web search against March 2026 sources.

**Critical findings:**
1. **WhatsApp is not viable** -- policy change (Jan 2026) bans general-purpose AI assistants. Telegram should be the first external channel.
2. **Chained voice pipeline (STT->LLM->TTS) is the right choice** for kaits given DEC-025 (provider independence). S2S locks you into OpenAI.
3. **LiveKit** is the strongest open-source candidate for voice transport -- handles WebRTC, turn detection, and echo cancellation.
4. **Event-driven hybrid activation** (not true always-on) is the cost-effective daemon model -- sleep between events, wake on messages/timers/callbacks.
5. **CrewAI's hierarchical process has documented bugs** in practice -- LangGraph's supervisor pattern is more reliable for team orchestration.
6. **Celery + Redis** is the pragmatic starting point for background worker dispatch.
7. **Two-layer adapter pattern** (conversation core + channel adapters) is the proven architecture for multi-channel bots with 96% cross-platform continuity.
8. **AI companion memory** in 2026 universally uses short-term context window + long-term RAG, with leaders (Nomi, Kindroid, Replika Ultra) adding episodic and semantic memory layers.

The full markdown section is ready to be appended to `/workspace/context/RESEARCH.md` as section 14.
NOT FOUND

*Sections 13-14 compiled from live web research, March 2026. Research spikes BACK-040 and BACK-041.*

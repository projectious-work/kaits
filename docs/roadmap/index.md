# Roadmap Overview

kaits is built in phases. Each phase delivers a working, demoable artifact before the next phase begins. This approach — from DEC-002 — keeps complexity earned rather than assumed. The roadmap is a living document; the backlog (`context/BACKLOG.md`) is the ground truth for what is actively in flight.

## Phase 0 — MVP

The first working version: a Reflex dashboard with three agent cards (Assistant, PM, Researcher), a real-time chat interface for each, and streamed LLM responses via the Anthropic SDK. Conversation history is held in server-side session memory (SQLite persistence lands in Phase 1). The goal is to validate the core interaction model — talking to agents in character, in a real UI — before adding any infrastructure complexity. Agent levels and XP are displayed but not enforced. See [Phase 0](phase-0.md) for scope and success criteria.

## Phase 1 — Multi-Agent Foundation

Agents gain the ability to hand work off to each other via a structured handoff format. A hierarchical task tree structure (parent tasks, child tasks, dependencies) is introduced, and the PM agent takes on task decomposition. Autonomy boundaries (supervised / guided / autonomous) become operational — enforced at runtime, not just decorative. Multi-model support is unlocked so agents can use OpenAI or self-hosted alternatives alongside Anthropic. A YAML editor in the dashboard lets users modify agent definitions without touching files directly. See [Phase 1](phase-1.md) for details.

## Phase 2 — Progression and Production

The RPG progression system becomes functional: XP tracking, level gating, skill acquisition, and character sheets visible in the dashboard. Authentication secures the interface; secrets management (SOPS + age) makes it safe to run with real credentials in version control. The database migrates from SQLite to PostgreSQL for production-grade durability and concurrency. An execution engine (LangGraph or a custom kaits graph) replaces the direct async handler approach. MCP (Model Context Protocol) support adds structured tool use. See [Phase 2–4](phase-2-4.md) for the full outline.

## Phase 3 — Kubernetes Native

kaits is packaged for cloud-native deployment: Docker Compose for local production, a Helm chart for Kubernetes, and an `AgentSession` Custom Resource Definition that lets Kubernetes manage agent lifecycle natively. Redis-backed checkpointing means long-running tasks survive pod restarts. Agent execution is isolated in sandboxed containers with resource limits per autonomy level. A warm pool of pre-initialised agent containers reduces cold-start latency. See [Phase 2–4](phase-2-4.md) for details.

## Phase 4 — Enterprise and Ecosystem

Role-based access control (RBAC) and multi-tenant support make kaits suitable for teams and organisations. Cost tracking and OpenTelemetry-based observability are built in. An agent marketplace lets the community publish, discover, and install agents and skill packs. A fully visual, no-code agent builder covers drag-and-drop skill assignment, prompt editing with live preview, and cost estimates. The long-term vision is an MMORPG-inspired ecosystem: portable agent identities, team compositions, shared economies of skills, and agents that genuinely grow with use. See [Phase 2–4](phase-2-4.md) for the full vision.

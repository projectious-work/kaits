# Design Decisions

Significant decisions are recorded in `context/DECISIONS.md` (in the repository root) using `DEC-NNN` identifiers. That file is the authoritative record — it includes full rationale, status, and the date each decision was confirmed. This page provides a reader-friendly summary of the decisions most relevant to kaits's architecture.

## DEC-001 — Reflex for the frontend

**Reflex.dev** was chosen as the web framework. A Python-first full-stack framework eliminates the context-switch cost of maintaining a separate JavaScript frontend. The Python ecosystem also aligns naturally with AI tooling. Alternatives were evaluated and Reflex was confirmed as the best fit. Server-side state management over WebSocket means all business logic, including LLM calls, stays in Python.

## DEC-002 — Step-wise development

The project starts with the simplest possible artifact — a working dashboard with agent cards and a chat interface — before adding infrastructure, Kubernetes, or advanced features. This reduces initial complexity and allows core concepts to be validated early. Every phase builds on a working foundation. Complexity is earned, not assumed.

## DEC-003 — Multi-model support, no vendor lock-in

The architecture is designed to support any LLM provider: Claude (Anthropic), OpenAI, and self-hosted models (vLLM, Ollama) via OpenAI-compatible APIs. Agent YAML files specify `model.provider` and `model.model` independently, so swapping providers requires only a config change. The backend abstraction must not bake in assumptions specific to any one provider.

## DEC-004 — YAML + UI builder for agent definitions

Agents are defined in YAML files — version-controllable, diff-able, composable. A visual UI builder (planned for Phase 1) will provide a graphical editing experience that produces the same underlying YAML schema. Developers use files; non-technical users use the UI. Both produce the same output and are first-class citizens.

## DEC-007 — API-first, self-host later

Start with commercial LLM APIs (Claude, OpenAI). Pay-per-use means zero infrastructure overhead during early development. The backend abstraction must not lock in to any provider. Self-hosted models (vLLM on vast.ai, local Ollama) are a valid future option once model quality is comparable and cost justifies the infrastructure overhead.

## DEC-009 — MVP definition

The smallest valuable artifact is: a Reflex dashboard showing three agents with their profiles, plus a chat interface for each with real-time streaming. Concrete, demoable, and limited enough to ship quickly. Everything else — level gating, task management, multi-agent communication, Kubernetes — comes after this baseline works and is validated.

## DEC-011 — Autoresearch principles adopted

Karpathy's autoresearch loop (receive objective → plan → execute → evaluate → iterate) is adopted as the core agentic design pattern. Key implications: system prompts define behaviour (not code), evaluation metrics are fixed up front, conversation history is the working memory, and abstraction is minimised. Single-agent simplicity is validated before multi-agent complexity is introduced. See [Agent Execution](agent-execution.md) for how this manifests in the codebase.

## DEC-015 — RPG-style gamification with level gating

Agent capabilities are gated by an RPG-inspired leveling system. Levels (Junior → Mid → Senior → Principal) control model quality, context budget, tool slots, autonomy defaults, and retry budget. XP is earned from task completion, quality ratings, and efficiency. In the MVP, levels are informational only — displayed on agent cards but not enforced. Functional gating lands in Phase 2.

The RPG metaphor serves two purposes: it creates intuitive cost discipline (junior agents run cheaper models) and it creates earned trust (autonomy increases with a proven track record). Managing agents feels like developing a team, not filling in a config file.

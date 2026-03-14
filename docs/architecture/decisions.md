# Design Decisions

Significant decisions are recorded in `context/DECISIONS.md` (in the repository root) using `DEC-NNN` identifiers. That file is the authoritative record — it includes full rationale, status, and the date each decision was confirmed. This page provides a reader-friendly summary of the decisions most relevant to kaits's architecture.

## DEC-001 — Reflex for the frontend

**Reflex.dev** was chosen as the web framework. A Python-first full-stack framework eliminates the context-switch cost of maintaining a separate JavaScript frontend. The Python ecosystem also aligns naturally with AI tooling. Server-side state management over WebSocket means all business logic, including LLM calls, stays in Python.

## DEC-002 — Step-wise development

The project starts with the simplest possible artifact — a working dashboard with agent cards and a chat interface — before adding infrastructure, Kubernetes, or advanced features. Complexity is earned, not assumed.

## DEC-003 — Multi-model support, no vendor lock-in

The architecture supports any LLM provider: Claude (Anthropic), OpenAI, and self-hosted models (vLLM, Ollama) via OpenAI-compatible APIs. Agent definitions specify `model.provider` and `model.model` independently. The provider abstraction (`kaits/providers.py`) maps provider names to streaming implementations.

## DEC-004 — YAML + UI builder for agent definitions

Agents can be defined via YAML files (seed data) or the character creator UI (primary). Both produce the same `AgentDefinition` stored in the database.

## DEC-007 — API-first, self-host later

Start with commercial LLM APIs. Self-hosted models are supported via OpenAI-compatible endpoints.

## DEC-009 — MVP definition

A Reflex dashboard showing three agents with profiles and streaming chat. Everything else comes after this baseline is validated.

## DEC-011 — Autoresearch principles adopted

Karpathy's autoresearch loop is the core agentic design pattern: system prompts define behaviour, conversation history is working memory, abstraction is minimised.

## DEC-015 — RPG-style gamification with level gating

Agent capabilities are gated by levels (Junior → Mid → Senior → Principal). Levels control model quality, context budget, tool slots, and autonomy. XP is earned from task completion and quality ratings. The RPG metaphor creates intuitive cost discipline and earned trust.

## DEC-018 — SQLite for conversation persistence

Write-through caching: messages are stored in memory (for streaming) and persisted to SQLite after each exchange. Raw `sqlite3` with no ORM, per the minimal-dependency philosophy.

## DEC-019 — Free-text personality fields

Agents have three personality fields — **traits**, **dispositions**, and **guidelines** — on top of structured RPG stats. These are free-text strings interpreted by the LLM at runtime. The character creator UI is the primary way to set them; the database is the source of truth.

## DEC-020 — Company simulation as long-term vision

kaits models a real company, not a training tool. Departments, process templates, and org charts are Phase 3+ aspirations that inform architecture without blocking current work.

## DEC-021 — Voice interaction is paramount

Speech input (STT) and spoken output (TTS) with agents via the browser's Web Speech API. Client-side only, no server-side processing or additional dependencies.

## DEC-022 — Frontend design: pragmatic RPG with enterprise acceptability

Three-phase UI strategy: (A) polish — surface existing state like XP, personality, gates; (B) RPG elements — level-tiered visuals, character sheets; (C) voice-first improvements. RPG gamification must remain professional enough for enterprise stakeholders.

## DEC-023 — Configuration and logging with minimal dependencies

Adopt yaafc-pt's patterns (hierarchical config, structured logging) using only `python-dotenv` + stdlib. `Settings` dataclass replaces scattered defaults. `dictConfig` with console handler (always) and rotating JSON file handler (opt-in via `LOG_FILE_ENABLED`).

---

!!! note
    For the full decision record with detailed rationale, see `context/DECISIONS.md` in the repository root.

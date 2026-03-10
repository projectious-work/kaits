# Phase 1 — Multi-Agent Foundation

**Status:** Planned

## Overview

Phase 1 makes kaits a genuine multi-agent system. Agents can hand work off to each other, tasks become structured and hierarchical, autonomy levels are enforced at runtime, and the model backend becomes swappable. The core interaction model validated in Phase 0 is extended into a collaborative agent team.

## Items

### Agent-to-Agent Handoffs

Agents can delegate subtasks to other agents using the structured handoff format (DEC-005). A handoff includes context, objective, constraints, and expected output. The receiving agent picks up the handoff, executes, and returns a result. The initiating agent continues with the result in context.

This is the foundation for all multi-agent workflows. The handoff format is designed to be inspectable — visible in the dashboard so users understand what is happening and can intervene if needed.

### Hierarchical Task Trees

Tasks support parent-child nesting (DEC-014). The PM agent decomposes a high-level objective into a task tree with dependencies. Users can inspect and restructure the tree in the dashboard. Leaf tasks are executed by the assigned agent; parent tasks track aggregate status. This mirrors how real project work is organised — a PM breaks down a project, assigns work, and tracks progress.

### Autonomy Boundaries

Three autonomy levels are enforced programmatically:

| Level | Behaviour |
|---|---|
| `supervised` | Every action requires explicit human approval before execution. |
| `guided` | The agent proposes a plan; the human approves before execution begins. Subsequent steps run without approval unless a boundary is crossed. |
| `autonomous` | The agent executes within its defined scope without per-step approval. Blockers and significant decisions are escalated. |

The autonomy level is set per agent in the YAML definition and can be overridden per task. Agents earn higher autonomy levels through XP and track record (enforced in Phase 2). In Phase 1, the boundaries are enforced by the execution engine but not yet gated by XP.

### Multi-Model Support

The backend abstraction introduced in Phase 0 is extended to support OpenAI-compatible APIs. This includes:

- OpenAI (GPT-4o, o1, etc.) via `provider: openai`
- Self-hosted models via vLLM or Ollama (OpenAI-compatible endpoint) via `provider: openai-compatible`

A provider registry maps provider names to client implementations. Switching a single agent to a different model or provider requires only a YAML change — no application code changes. `OPENAI_API_KEY` and `base_url` configuration are introduced as needed.

### YAML Editor in Dashboard

A built-in code editor in the dashboard lets users view and modify agent YAML definitions without leaving the browser. Changes are applied on save (requires a server reload to take effect in Phase 1; live reload is a Phase 2 goal). This completes the dual-format vision from DEC-004: developers use files directly; other users use the in-browser editor. Both produce the same underlying YAML schema.

## Architecture Implications

Phase 1 requires evaluating and adopting an execution engine (LangGraph or a custom kaits graph) to handle task graphs, state checkpointing, and human-in-the-loop approval flows. See [Agent Execution](../architecture/agent-execution.md) for the evaluation criteria.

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

### Multi-Model Support ✅

!!! success "Completed"
    Multi-model support was delivered ahead of schedule (BACK-018). Anthropic, OpenAI, and OpenAI-compatible providers are all functional.

The provider abstraction in `kaits/providers.py` maps provider names to streaming implementations. Switching models requires only a configuration change — via the character creator UI or agent definition.

### Character Creator UI ✅

!!! success "Completed"
    The character creator (BACK-019) and DB-backed agent model (BACK-024) were delivered ahead of schedule, superseding the planned YAML editor.

A 4-step guided wizard (Identity → Personality → Configuration → Review) lets users create agents in the dashboard without editing files. The database is the source of truth; YAML files are seed data only. This completes the DEC-004 vision in a more user-friendly way than a raw YAML editor.

## Architecture Implications

Phase 1 requires evaluating and adopting an execution engine (LangGraph or a custom kaits graph) to handle task graphs, state checkpointing, and human-in-the-loop approval flows. See [Agent Execution](../architecture/agent-execution.md) for the evaluation criteria.

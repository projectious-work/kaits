# Phase 0 — MVP

**Status:** Complete (BACK-004)

## What's In

Phase 0 delivers the smallest artifact that demonstrates the core kaits value proposition: a working dashboard where you can select an agent and have a real, streamed conversation with it.

- **Dashboard home** — A sidebar listing three agent cards (Assistant, PM, Researcher). Each card shows the agent's name, role, level badge, XP, status indicator, goal, and skills. Clicking a card opens that agent's conversation.
- **Chat with all three agents** — A full chat interface per agent with real-time streamed responses. Each agent responds in character, guided by its system prompt.
- **Agent profiles** — Role, level (Junior), and XP are displayed on every card. Informational only in this phase; capability gating is a Phase 2 concern.
- **Conversation persistence** — Chat history is held in server-side session memory. Histories are available for the duration of the server process; database persistence is a Phase 1 addition.
- **Dark theme** — Reflex Radix UI dark mode with a blue accent colour.

## What's Out

The following are explicitly excluded from Phase 0 to keep scope small and the core interaction model focused:

- Level gating and XP earning
- Multi-model support (OpenAI, self-hosted)
- Agent-to-agent communication and handoffs
- Task management and task trees
- Kubernetes, Docker Compose, or Helm deployment
- Authentication and secrets management
- YAML editor in the dashboard
- MCP or active tool use (tools listed in YAML are informational only)

## Success Criteria

Phase 0 is complete when all four conditions are met:

1. Three agent cards render in the sidebar with the correct name, role, level, and skills drawn from their YAML definitions.
2. Clicking an agent card opens its chat panel, and sending a message returns a streamed response in real time.
3. Each agent responds in character — the Assistant is helpful and general-purpose, the PM is task-oriented and action-biased, the Researcher asks clarifying questions and structures findings clearly.
4. Conversation history is available within a running server session — messages are preserved while switching between agents and are not lost on page refresh within the same session.

## Agents

| Agent | Role | Model | Autonomy |
|---|---|---|---|
| `assistant` | General Assistant | `claude-haiku-4-5-20251001` | autonomous |
| `pm` | Project Manager | `claude-haiku-4-5-20251001` | guided |
| `researcher` | Researcher | `claude-haiku-4-5-20251001` | guided |

All three run on the same Anthropic Haiku model in the MVP. Model selection per level is a Phase 2 feature.

## Architecture

- **Framework:** Reflex (Python full-stack, server-side state, WebSocket streaming)
- **Conversation storage:** Server-side session memory (SQLite persistence planned for Phase 1)
- **LLM:** Direct Anthropic SDK — no orchestration framework
- **Agent definitions:** YAML files in `agents/`, loaded at startup

See [Agent Execution](../architecture/agent-execution.md) and [State Management](../architecture/state-management.md) for implementation details.

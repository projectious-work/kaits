# Agent Execution

## Execution Model

Agents execute as **async tasks within the Reflex event loop**. There is no external execution framework — no LangGraph, no CrewAI, no custom graph engine. The design is intentionally minimal: one async event handler per message, one streaming API call, one state update loop.

### Message Flow

When the user sends a message, `ChatState.send_message` runs the following sequence:

1. **Build API messages** — Assemble the full conversation history for the current agent from `ChatState.histories`, excluding the empty assistant placeholder added at the start of the turn.
2. **Resolve provider** — Call `get_provider(agent.model_provider, agent.model_base_url)` to get the streaming implementation.
3. **Stream tokens to state** — For each text token yielded by the provider's `stream()` method, append it to the assistant placeholder in `histories` and `yield` to push the delta to the client via WebSocket.
4. **Persist** — Write-through both messages (user + assistant) to SQLite via `save_message()`.
5. **Award XP** — On successful exchange, award 5 XP and check for level promotion. If promoted, set the promotion toast.
6. **Finalise** — Clear the `processing` flag when the stream completes or an error is caught.

The agent's `system_prompt` (from its database definition) is passed as the `system` parameter on every call. This is the primary mechanism for giving each agent a distinct personality and behavioural contract.

### No Framework by Design

kaits deliberately avoids execution frameworks. The rationale (DEC-002, DEC-011):

- Frameworks add abstraction before the core interaction model is validated.
- A single async handler is easy to reason about, test, and debug.
- Streaming in Reflex works naturally with Python async generators — no adapter layer needed.
- The autoresearch principle of *single-agent simplicity first* applies: validate the basics before introducing orchestration complexity.

### Provider Abstraction

LLM calls go through a provider abstraction layer (`kaits/providers.py`). The `get_provider(name, base_url)` factory returns the appropriate streaming implementation:

| Provider | Implementation | API |
|---|---|---|
| `anthropic` | `AnthropicProvider` | Anthropic SDK (`anthropic.AsyncAnthropic`) |
| `openai` | `OpenAIProvider` | httpx SSE to OpenAI Chat Completions |
| `openai-compatible` | `OpenAIProvider` | httpx SSE to any OpenAI-compatible endpoint |

All providers implement the same `Provider` ABC with a single `stream()` method that yields text chunks. `ChatState.send_message` calls `get_provider()` with the agent's configured `model_provider` and `model_base_url`, then streams via the returned provider. The agent's personality fields (traits, dispositions, guidelines) are included in the system prompt context.

## Error Handling

Provider errors (`ProviderError`) are caught and written into the assistant message bubble as a human-readable error string. Missing API keys are caught early with a clear message before the API call is attempted. The `processing` flag is always cleared so the input field is re-enabled regardless of outcome. The conversation remains usable after an error.

## Dual-Path Execution (DEC-026)

kaits distinguishes two agent classes that use different execution paths:

**Automation agents** (`agent_class: automation`) — heartbeat-driven, use API providers (Anthropic/OpenAI pay-per-token), run continuously in the background. The heartbeat scheduler ticks at a configurable interval; on each tick the agent evaluates standing tasks and pending work.

**Subscription agents** (`agent_class: subscription`) — human-initiated, use subscription-tier providers (Claude Code SDK). They only run when the human starts them explicitly. Tasks assigned to subscription agents receive a `requires_human_review = True` flag automatically. The human reviews the task in the unified task panel and clicks Execute to launch the agent session.

Automation agents **never** directly invoke subscription agents. The human always bridges the gap — tasks flow from automation agent → task panel → human review → Execute. This is a legal compliance requirement (DEC-026), not just a UX choice.

## Heartbeat Scheduler (`kaits/heartbeat.py`)

The heartbeat loop runs as a background async task. On each tick it:

1. Loads pending tasks from the database.
2. Evaluates standing tasks (recurring duties) for their next-due time.
3. Delegates ready work to automation agents.
4. Emits a `heartbeat_tick` event to the event log.
5. Suppresses `heartbeat_ok` events (noise reduction — only failures are prominently logged).

The tick interval is configured via `HEARTBEAT_INTERVAL_SECONDS` in `.env`.

## Agent-to-Agent Handoffs (`kaits/handoff.py`)

Agents transfer work using the structured handoff format (DEC-005). A `HandoffDefinition` carries the source agent, target agent or department, task ID, context payload, and a summary. The handoff is recorded as an event in the event log and creates a new task (or updates an existing one) targeted at the receiving agent.

## Lifecycle Hooks (`kaits/hooks.py`)

Trigger definitions (`triggers/*.yaml`) describe event→condition→action chains. When a trigger event fires (e.g., `task_completed`, `deployment_succeeded`), `activate_trigger()` evaluates the condition, runs the action chain, and emits a `trigger_fired` event. Triggers are deterministic — they bypass agent discretion for mandatory process steps like release checklists and quality gates.

## Process Watchdog (`kaits/watchdog.py`)

The Process Watchdog is a heartbeat agent that monitors trigger state and evaluates Definition of Done criteria on its regular tick. It reads process documents (referenced via `process_ref` in trigger definitions) and delegates follow-up tasks to the appropriate agents when DoD criteria are not met.

## Autoresearch Iteration Pattern

Adopted in DEC-011, the autoresearch pattern (from Andrej Karpathy's work) defines a clean agentic loop:

1. Receive objective
2. Plan approach
3. Execute (time-boxed)
4. Evaluate against a fixed metric
5. Accept or reject the result
6. Iterate

Key principles that kaits adopts from this model:

- **Human programs the agent, not the code** — the system prompt defines behaviour; no per-task code changes.
- **Fixed evaluation metrics** — success criteria are defined up front, not inferred at runtime.
- **Implicit memory via history** — the conversation history is the agent's working memory; the event log and SQLite-backed conversation history serve as the durable memory store.
- **Minimal abstraction** — the loop is visible in the code, not hidden inside a framework.

This pattern will become the default execution model for autonomous agents in Phase 2, when autonomy boundaries are enforced programmatically and the loop runs without per-step human approval.

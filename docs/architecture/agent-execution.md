# Agent Execution

## MVP Execution Model

In Phase 0, agents execute as **async tasks within the Reflex event loop**. There is no external execution framework — no LangGraph, no CrewAI, no custom graph engine. The design is intentionally minimal: one async event handler per message, one streaming API call, one state update loop.

### Message Flow

When the user sends a message, `ChatState.send_message` runs the following sequence:

1. **Build API messages** — Assemble the full conversation history for the current agent from `ChatState.histories`, excluding the empty assistant placeholder added at the start of the turn.
2. **Open a streaming call** — Call `anthropic.AsyncAnthropic().messages.stream(...)` with the agent's configured model, system prompt, and assembled message history.
3. **Stream tokens to state** — For each text token yielded by the SDK's `text_stream`, append it to the assistant placeholder in `histories` and `yield` to push the delta to the client via WebSocket.
4. **Finalise** — Clear the `processing` flag when the stream completes or an error is caught.

The agent's `system_prompt` (from its YAML definition) is passed as the `system` parameter on every call. This is the primary mechanism for giving each agent a distinct personality and behavioural contract.

### No Framework by Design

The MVP deliberately avoids execution frameworks. The rationale (DEC-002, DEC-011):

- Frameworks add abstraction before the core interaction model is validated.
- A single async handler is easy to reason about, test, and debug.
- Streaming in Reflex works naturally with Python async generators — no adapter layer needed.
- The autoresearch principle of *single-agent simplicity first* applies: validate the basics before introducing orchestration complexity.

### Direct Anthropic SDK

The Anthropic SDK (`anthropic.AsyncAnthropic`) is called directly. The agent YAML specifies `model.provider` and `model.model`; the loader populates `AgentDefinition.model_name`. In the MVP, only the `anthropic` provider is wired up. The model name is passed through without transformation, so any Anthropic model slug is valid.

## Error Handling

API errors (`anthropic.APIError`) are caught and written into the assistant message bubble as a human-readable error string. The `processing` flag is always cleared so the input field is re-enabled regardless of outcome. The conversation remains usable after an error.

## Future: Execution Engine Evaluation

Phase 1 will introduce agent-to-agent handoffs and task trees, which require a richer execution model. Candidates under evaluation:

- **LangGraph** — Graph-based agent orchestration with native support for cycles, human-in-the-loop, and checkpointing. Strong fit for supervised autonomy boundaries.
- **Custom graph** — A lightweight kaits-native task graph that mirrors the hierarchical task structure (DEC-014) without pulling in a full framework dependency.

The decision will be made when Phase 1 begins, informed by the MVP's operational experience. See [Design Decisions](decisions.md) for the criteria that will guide the choice.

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
- **Implicit memory via history** — the conversation history is the agent's working memory; no external memory store in Phase 0.
- **Minimal abstraction** — the loop is visible in the code, not hidden inside a framework.

This pattern will become the default execution model for autonomous agents in Phase 2, when autonomy boundaries are enforced programmatically and the loop runs without per-step human approval.

# State Management

## How Reflex State Works

Reflex uses a server-side state model. Every user session gets its own isolated `State` instance running on the server. The browser never holds application state directly — it renders whatever the server sends and dispatches events back to the server when the user interacts with the UI.

State changes are pushed to the client over a persistent WebSocket connection as compact diffs, keeping the UI in sync without full page reloads. This means all business logic, LLM calls, and data manipulation happen server-side in Python. There is no separate API to write — Reflex event handlers are the API.

## ChatState

`ChatState` (defined in `kaits/state/chat.py`) is the single state class for the MVP. It manages all data needed by the chat interface.

```python
class ChatState(rx.State):
    current_agent: str = "assistant"
    histories: dict[str, list[dict[str, str]]] = {}
    processing: bool = False
    _agents: dict[str, AgentDefinition] = {}
```

| Field | Type | Purpose |
|---|---|---|
| `current_agent` | `str` | Name of the agent currently selected in the sidebar |
| `histories` | `dict[str, list[dict]]` | Per-agent conversation history, keyed by agent name. Each entry is `{"role": "user"|"assistant", "content": "..."}` |
| `processing` | `bool` | `True` while a streaming response is in flight. Disables the input field and send button |
| `_agents` | `dict[str, AgentDefinition]` | Private cache of loaded agent definitions (prefixed with `_` so Reflex does not serialise it to the client) |

### Computed Vars

Reflex computed vars (`@rx.var`) are derived values that update automatically when the underlying state changes:

- **`agents_list`** — All loaded agent definitions as serialisable dicts. Used by the sidebar to render agent cards via `rx.foreach`.
- **`current_agent_def`** — The selected agent's profile, used by the chat panel header.
- **`messages`** — The conversation history for `current_agent`, sliced from `histories`. Used by the message list component.

## Streaming

Streaming LLM responses are implemented using Python async generators. Reflex event handlers can `yield` mid-execution; each `yield` flushes the current state delta to the client over the WebSocket connection.

The `send_message` handler follows this pattern:

1. Append the user message to the history.
2. Append an empty assistant placeholder to the history.
3. Set `processing = True` and `yield` — the client immediately shows the disabled input.
4. Open a streaming call to the Anthropic SDK (`client.messages.stream`).
5. For each text token received, append it to the placeholder's `content` and `yield` — the client re-renders the partial response in real time.
6. On completion or error, set `processing = False` and return.

```python
async with client.messages.stream(...) as stream:
    async for text in stream.text_stream:
        self.histories[self.current_agent][-1]["content"] += text
        self.histories = self.histories  # trigger state diff
        yield
```

The reassignment `self.histories = self.histories` is required to tell Reflex that the nested dict has changed and a state delta should be computed. Without it, Reflex cannot detect the mutation.

## Conversation Persistence

Conversation history is persisted to SQLite via the Reflex built-in database (configured in `rxconfig.py` as `sqlite:///kaits.db`). Histories survive server restarts — users return to their previous conversations without data loss.

!!! info
    In the MVP, `histories` is held in server-side session memory and written to SQLite on state serialisation. Explicit ORM models for conversations (with queryable history, search, and export) are planned as part of the Phase 2 PostgreSQL migration.

## State Isolation

Each browser session (tab) gets an independent `ChatState` instance. Conversations are not shared between sessions or tabs. Multi-user support with shared agent state is a Phase 2+ concern.

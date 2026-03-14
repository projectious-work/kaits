# Frontend Architecture

kaits uses [Reflex](https://reflex.dev) — a Python-native full-stack framework that compiles to React. All UI and business logic is written in Python. There is no separate JavaScript codebase.

## How Reflex Works

Reflex runs a FastAPI server. Each browser session connects over a persistent WebSocket and receives state diffs as compact JSON patches. The browser renders a React app generated from your Python component tree. Developers write event handlers in Python; Reflex routes browser events to the correct handler on the server.

!!! info "No API layer needed"
    Event handlers _are_ the API. You do not write REST endpoints or manage serialisation manually — Reflex handles the wire protocol.

## Component Hierarchy

```
kaits/kaits.py — index() page
├── sidebar()
│   ├── rx.foreach(ChatState.agents_list, agent_card)
│   └── "New Agent" button → CreatorState.open_creator
├── rx.box → chat_panel()     (kaits/components/chat.py)
│   ├── personality_header()  — agent name, role, personality preview
│   ├── message_list()        — scrollable bubble history
│   ├── input_bar()           — text input + send + voice controls
│   └── promotion_toast()     — level-up overlay (rx.cond gated)
└── character_creator_dialog()  (kaits/components/creator.py)
    ├── Step 1: Identity       — name, role, goal
    ├── Step 2: Personality    — traits, dispositions, guidelines
    ├── Step 3: Configuration  — model, autonomy, skills, tools, system prompt
    └── Step 4: Review         — summary + gate warnings
```

`agent_card` (defined in `kaits/components/agent_card.py`) is rendered by `rx.foreach` — it receives one element of `ChatState.agents_list` and displays avatar, level badge, autonomy badge, live status badge, XP progress bar, goal, personality preview, and skills.

## State Management

Two `rx.State` subclasses cover all application state:

**`ChatState`** (`kaits/state/chat.py`) — conversations and agent data:

| Var | Type | Purpose |
|---|---|---|
| `current_agent` | `str` | Selected agent name |
| `histories` | `dict[str, list[dict]]` | Per-agent conversation history |
| `processing` | `bool` | `True` while a response streams |
| `voice_enabled` | `bool` | Spoken output toggle |
| `is_listening` | `bool` | STT active flag |
| `promotion_toast` | `str` | Set on level-up; cleared by dismiss |
| `_agents` | `dict[str, AgentDefinition]` | Private agent cache (not sent to client) |

**`CreatorState`** (`kaits/state/creator.py`) — wizard form fields:

| Var | Type | Purpose |
|---|---|---|
| `show_creator` | `bool` | Dialog open/closed |
| `step_index` | `int` | Current wizard step (0–3) |
| `agent_*` | `str` | One field per form input |
| `errors` | `list[str]` | Validation messages |
| `gate_warnings` | computed | Gate violations for current config |

### Computed Vars

`@rx.var` properties derive values from state and update automatically:

- `ChatState.agents_list` — all agents as serialisable dicts, with live `status` field
- `ChatState.current_agent_def` — selected agent's profile dict for the chat header
- `ChatState.messages` — current agent's conversation slice
- `CreatorState.review_summary` — form values collected for the review step
- `CreatorState.gate_warnings` — calls `check_gate_violations` on the in-progress agent

## Streaming Pattern

Reflex event handlers can `yield` mid-execution. Each `yield` flushes the current state delta to the client over WebSocket, enabling real-time streaming:

```python
async for text in provider.stream(model=..., system=..., messages=...):
    self.histories[self.current_agent][-1]["content"] += text
    self.histories = self.histories  # trigger state diff
    yield
```

The self-assignment `self.histories = self.histories` is required because Reflex tracks mutations by detecting assignment to top-level vars. Mutating a nested dict in place without reassigning the top-level var produces no state diff.

## Voice Integration

Voice uses client-side browser APIs invoked via `rx.call_script()` — no server-side audio processing.

**Speech-to-text (STT):** `start_listening` injects a JavaScript snippet that calls the [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API) (`SpeechRecognition`). The transcript is returned to the `handle_voice_input` callback, which forwards it to `send_message`.

**Text-to-speech (TTS):** After a successful response, if `voice_enabled` is `True`, `send_message` emits a `call_script` to `window.speechSynthesis.speak(new SpeechSynthesisUtterance(...))`. The response text is encoded with `json.dumps` to safely escape quotes and control characters before interpolation into the JS string.

## Key Conventions

| Convention | Reason |
|---|---|
| No f-strings in component templates | Reflex resolves `rx.Var` lazily at render time; f-strings evaluate immediately in Python, producing wrong values |
| `rx.cond(condition, a, b)` for conditionals | Ternary logic in Reflex component trees |
| `rx.match(var, (val, result), ..., default)` | Pattern-matching equivalent (used for level-coloured badges) |
| `rx.foreach(iterable, component_fn)` | Iterate over reactive lists (e.g. agent cards, message bubbles) |
| Explicit setters (`set_agent_name`, etc.) | Required since Reflex 0.8.9 — auto-generated setters are deprecated |
| `_` prefix for private vars | Prevents Reflex from serialising the var to the client (used for `_agents`, `_db_path`) |

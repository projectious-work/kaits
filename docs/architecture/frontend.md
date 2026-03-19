# Frontend Architecture

kaits uses [Reflex](https://reflex.dev) — a Python-native full-stack framework that compiles to React. All UI and business logic is written in Python. There is no separate JavaScript codebase.

## How Reflex Works

Reflex runs a FastAPI server. Each browser session connects over a persistent WebSocket and receives state diffs as compact JSON patches. The browser renders a React app generated from your Python component tree. Developers write event handlers in Python; Reflex routes browser events to the correct handler on the server.

!!! info "No API layer needed"
    Event handlers _are_ the API. You do not write REST endpoints or manage serialisation manually — Reflex handles the wire protocol.

## Page Routes

| Route | Page function | State loaded |
|---|---|---|
| `/` | `dashboard_page` | `ChatState`, `DashboardState`, `BudgetState`, `NotificationState` |
| `/chat` | `chat_page` | `ChatState` |
| `/tasks` | `tasks_page` | `ChatState`, `TaskState`, `SyncState`, `NotificationState` |
| `/skills` | `skills_page` | `ChatState`, `SkillTreeState` |
| `/projects` | `projects_page` | `ChatState`, `ProjectState` |
| `/settings` | `settings_page` | `ChatState`, `SettingsState` |

## Component Hierarchy

```
kaits/kaits.py — dashboard_page() [route="/"]
├── nav_sidebar()
│   ├── nav links: Dashboard / Chat / Tasks / Skills / Projects / Settings
│   ├── _party_status_bar()     — team XP, agent count, top level
│   └── rx.foreach(ChatState.agents_list, agent_card)
├── kpi_row()                    (kaits/components/kpi_cards.py)
│   └── 5 KPI cards: Agents / Active Tasks / Done Today / Needs Review / Health
├── [toggle] task_flow_view()    (kaits/components/task_flow.py)
│   └── pipeline columns: Draft → Active → Executing → Review → Done
├── [toggle] office_floorplan_view()  (kaits/components/office_floorplan.py)
│   └── SVG rooms with agent avatars placed by department / role
├── activity_feed_panel()        (kaits/components/activity_feed.py)
├── heartbeat_panel()            (kaits/components/heartbeat_panel.py)
├── budget_panel()               (kaits/components/budget_panel.py)
├── status_bar()                 (kaits/components/status_bar.py)
└── character_creator_dialog()   (kaits/components/creator.py)
    ├── Step 1: Identity       — name, role, goal, department, reports_to
    ├── Step 2: Personality    — traits, dispositions, guidelines
    ├── Step 3: Configuration  — model, autonomy, skills, tools, system prompt
    └── Step 4: Review         — summary + gate warnings

kaits/kaits.py — chat_page() [route="/chat"]
├── nav_sidebar()
└── chat_panel()                 (kaits/components/chat.py)
    ├── personality_header()     — agent name, role, personality preview
    ├── message_list()           — scrollable bubble history
    ├── input_bar()              — text input + send + voice controls
    └── promotion_toast()        — level-up overlay (rx.cond gated)
```

`agent_card` (defined in `kaits/components/agent_card.py`) is rendered by `rx.foreach` — it receives one element of `ChatState.agents_list` and displays avatar, level badge, autonomy badge, live status badge, XP progress bar, goal, personality preview, and skills.

## State Management

Multiple `rx.State` subclasses cover application state, each scoped to a feature area:

**`ChatState`** (`kaits/state/chat.py`) — conversations, agent data, and sidebar:

| Var | Type | Purpose |
|---|---|---|
| `current_agent` | `str` | Selected agent name |
| `histories` | `dict[str, list[dict]]` | Per-agent conversation history |
| `processing` | `bool` | `True` while a response streams |
| `voice_enabled` | `bool` | Spoken output toggle |
| `is_listening` | `bool` | STT active flag |
| `promotion_toast` | `str` | Set on level-up; cleared by dismiss |
| `sidebar_collapsed` | `bool` | Collapsible sidebar state |
| `_agents` | `dict[str, AgentDefinition]` | Private agent cache (not sent to client) |

**`DashboardState`** (`kaits/state/dashboard.py`) — KPIs, pipeline, activity feed, floor plan:

| Var | Type | Purpose |
|---|---|---|
| `view_mode` | `str` | `"task_flow"` or `"office_view"` |
| `kpi_agent_count` | computed | Total agent count |
| `kpi_active_tasks` | computed | Tasks in assigned/executing/in_review |
| `kpi_done_today` | computed | Tasks completed today |
| `kpi_needs_review` | computed | Tasks with `requires_human_review` flag |
| `kpi_health` | computed | System health: `"good"`, `"warn"`, or `"critical"` |
| `pipeline_draft/active/executing/review/done` | computed | Pipeline column task lists |
| `activity_feed` | computed | Recent events formatted with color coding |
| `agent_floor_positions` | computed | Agent x/y positions on SVG floor plan |

**`BudgetState`** (`kaits/state/budget.py`) — token cost aggregation:

| Var | Type | Purpose |
|---|---|---|
| `total_cost_usd` | computed | All-time cost from event log |
| `cost_by_agent_list` | computed | Per-agent cost breakdown |
| `daily_trend` | computed | 14-day daily cost series |
| `budget_alerts` | computed | Active alerts from budget caps |

**`SettingsState`** (`kaits/state/settings.py`) — configuration page:

Manages company profile fields, model configuration, budget caps, logging
settings, API key validation, and system info counts. Changes to company profile
are written to `company.yaml`; model/logging changes update the in-memory
`Settings` singleton.

**`CreatorState`** (`kaits/state/creator.py`) — character creator wizard:

| Var | Type | Purpose |
|---|---|---|
| `show_creator` | `bool` | Dialog open/closed |
| `step_index` | `int` | Current wizard step (0–3) |
| `agent_*` | `str` | One field per form input |
| `errors` | `list[str]` | Validation messages |
| `gate_warnings` | computed | Gate violations for current config |

Other state modules: `TaskState`, `ProjectState`, `SkillTreeState`, `NotificationState`, `SyncState`.

### Computed Vars

`@rx.var` properties derive values from state and update automatically:

- `ChatState.agents_list` — all agents as serialisable dicts, with live `status` field
- `ChatState.current_agent_def` — selected agent's profile dict for the chat header
- `ChatState.messages` — current agent's conversation slice
- `ChatState.party_summary` — team-wide XP total, agent count, and top level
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

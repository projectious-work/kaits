# State Management

## How Reflex State Works

Reflex uses a server-side state model. Every user session gets its own isolated `State` instance running on the server. The browser never holds application state directly — it renders whatever the server sends and dispatches events back to the server when the user interacts with the UI.

State changes are pushed to the client over a persistent WebSocket connection as compact diffs, keeping the UI in sync without full page reloads. This means all business logic, LLM calls, and data manipulation happen server-side in Python. There is no separate API to write — Reflex event handlers are the API.

## State Modules

kaits splits state across multiple `rx.State` subclasses, each scoped to a feature area. All modules live under `kaits/state/`.

### ChatState (`kaits/state/chat.py`)

Manages agent data, conversation histories, streaming, voice, and sidebar layout.

```python
class ChatState(rx.State):
    current_agent: str = "assistant"
    histories: dict[str, list[dict[str, str]]] = {}
    processing: bool = False
    sidebar_collapsed: bool = False
    _agents: dict[str, AgentDefinition] = {}
```

| Field | Type | Purpose |
|---|---|---|
| `current_agent` | `str` | Name of the agent currently selected in the sidebar |
| `histories` | `dict[str, list[dict]]` | Per-agent conversation history, keyed by agent name |
| `processing` | `bool` | `True` while a streaming response is in flight |
| `sidebar_collapsed` | `bool` | Controls collapsible left nav sidebar |
| `_agents` | `dict[str, AgentDefinition]` | Private cache of loaded agent definitions |

**Computed vars:**

- **`agents_list`** — All agents as serialisable dicts with live `status` field. Used by the sidebar via `rx.foreach`.
- **`current_agent_def`** — The selected agent's profile, used by the chat panel header.
- **`messages`** — The conversation history for `current_agent`.
- **`party_summary`** — Team-wide totals: agent count, total XP, top level. Displayed in the party status bar.

### DashboardState (`kaits/state/dashboard.py`)

Aggregates KPIs, pipeline columns, activity feed, and floor plan positions from the raw agents and task lists.

| Computed var | Purpose |
|---|---|
| `kpi_agent_count` | Total loaded agents |
| `kpi_active_tasks` | Tasks in `assigned`, `executing`, or `in_review` |
| `kpi_done_today` | `task_completed` events with today's timestamp |
| `kpi_needs_review` | Tasks with `requires_human_review=True` in active states |
| `kpi_health` / `kpi_health_label` / `kpi_health_color` | System health derived from failed-task ratio |
| `pipeline_draft/active/executing/review/done` | Task lists per pipeline column (max 8 each) |
| `pipeline_counts` | Count per column for column headers |
| `activity_feed` | Last 20 events formatted as `{timestamp, event_type, source, summary, color}` |
| `agent_floor_positions` | Agent x/y positions in SVG rooms, keyed by department then role keywords |
| `floor_rooms` | Room rectangles for SVG rendering |
| `active_triggers_list` | Last 5 `trigger_fired` events |
| `heartbeat_ticks` | Last 10 heartbeat events as active/inactive dots |

Room placement (`_agent_room`) uses the agent's `department` field first (matched to room keys or keywords), then falls back to role keyword matching.

### BudgetState (`kaits/state/budget.py`)

Aggregates token costs from the event log. Cost data is stored in `event_log.payload` as JSON — no separate cost table. All aggregation uses SQLite `json_extract`.

| Computed var | Purpose |
|---|---|
| `total_cost_usd` | All-time cost formatted as a dollar string |
| `call_count` | Total LLM calls tracked |
| `cost_by_agent_list` | Per-agent cost breakdown sorted by spend |
| `daily_trend` | 14-day daily cost series for sparkline display |
| `budget_alerts` | Active alerts comparing caps against actual spend |

Budget caps are stored in the `budget_caps` table with `scope_type` (project/department/global), `scope_id`, `period` (daily/weekly/monthly/total), `limit_usd`, and `alert_pct`.

### SettingsState (`kaits/state/settings.py`)

Manages the settings page: company profile, model configuration, budget caps, logging, and API key validation.

On `on_load`, it reads the current state from `company.yaml`, the `Settings` singleton, and the `budget_caps` table. Writes:
- **Company profile** — saved to `company.yaml` and the module singleton.
- **Model/logging config** — saved to the in-memory `Settings` singleton (lost on restart without `.env`).
- **Budget caps** — persisted to the `budget_caps` table immediately.

The `validate_api_keys` handler calls each configured provider's `models.list` endpoint to confirm the key is valid.

### Other State Modules

- **`TaskState`** — Task list with filters (status, priority, agent, search), detail panel, and event timeline.
- **`CreatorState`** — Multi-step character creator wizard; includes gate validation computed var.
- **`ProjectState`** — Project CRUD and overview list.
- **`SkillTreeState`** — Role-based skill tree loading and skill selection.
- **`NotificationState`** — Attention badge count for tasks needing human review.
- **`SyncState`** — Event log → file materializer sync status and last-run timestamp.

## Streaming

Streaming LLM responses are implemented using Python async generators. Reflex event handlers can `yield` mid-execution; each `yield` flushes the current state delta to the client over the WebSocket connection.

The `send_message` handler follows this pattern:

1. Append the user message to the history.
2. Append an empty assistant placeholder to the history.
3. Set `processing = True` and `yield` — the client immediately shows the disabled input.
4. Open a streaming call to the provider.
5. For each text token received, append it to the placeholder's `content` and `yield` — the client re-renders the partial response in real time.
6. On completion or error, set `processing = False` and return.

```python
async with client.messages.stream(...) as stream:
    async for text in stream.text_stream:
        self.histories[self.current_agent][-1]["content"] += text
        self.histories = self.histories  # trigger state diff
        yield
```

The reassignment `self.histories = self.histories` is required to tell Reflex that the nested dict has changed and a state delta should be computed.

## Conversation Persistence

Conversation history is written through to SQLite after each exchange via `save_message()`. The `histories` dict is also restored from the database on `on_load` via `load_histories()`. Conversation history therefore survives server restarts.

## State Isolation

Each browser session (tab) gets an independent state instance for all modules. Conversations are not shared between sessions or tabs. Multi-user support with shared agent state is a Phase 2+ concern.

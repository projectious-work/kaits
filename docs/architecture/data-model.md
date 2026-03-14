# Data Model & Persistence

kaits uses SQLite via the Python standard library `sqlite3` module — no ORM, no migrations framework. The database is the single source of truth for all agent state. YAML files in `agents/` are seed data only, loaded once when the agents table is empty.

## Why raw sqlite3?

Per [DEC-001](decisions.md) (minimal dependencies, maximum ownership): the benefits of an ORM don't justify an additional dependency at this scale. Two tables, straightforward CRUD, and full control over schema details like `CHECK` constraints and triggers are easier to reason about in plain SQL than through an abstraction layer.

WAL mode is enabled on every connection (`PRAGMA journal_mode=WAL`) so concurrent reads don't block writes during streaming responses.

## Schema

### `agents` table

| Column | Type | Notes |
|---|---|---|
| `id` | `INTEGER PK` | Auto-increment |
| `name` | `TEXT UNIQUE` | Lowercase, hyphenated slug |
| `role` | `TEXT` | e.g. "Software Engineer" |
| `goal` | `TEXT` | Agent's primary objective |
| `level` | `TEXT` | `CHECK IN ('junior','mid','senior','principal')` |
| `xp` | `INTEGER` | `CHECK >= 0` |
| `skills` | `TEXT` | JSON array |
| `tools` | `TEXT` | JSON array |
| `autonomy` | `TEXT` | `CHECK IN ('supervised','guided','autonomous')` |
| `system_prompt` | `TEXT` | Injected before conversation history |
| `model_provider` | `TEXT` | `anthropic`, `openai`, `openai-compatible` |
| `model_name` | `TEXT` | Provider-specific model identifier |
| `model_base_url` | `TEXT` | Optional; overrides default endpoint |
| `traits` | `TEXT` | Free-text personality — tone, persona voice |
| `dispositions` | `TEXT` | Free-text — creativity bias, risk tolerance |
| `guidelines` | `TEXT` | Free-text — behavioural rules and constraints |
| `created_at` | `TEXT` | ISO-8601 UTC, set on insert |
| `updated_at` | `TEXT` | ISO-8601 UTC, maintained by trigger |

An `AFTER UPDATE` trigger keeps `updated_at` current without application code. `skills` and `tools` are stored as JSON arrays and round-tripped through `json.dumps`/`json.loads` in `agent_to_db_row` and `agent_from_db_row`.

### `messages` table

| Column | Type | Notes |
|---|---|---|
| `id` | `INTEGER PK` | Insertion order = message order |
| `agent` | `TEXT` | Agent name (indexed) |
| `role` | `TEXT` | `CHECK IN ('user','assistant')` |
| `content` | `TEXT` | Full message text |
| `created_at` | `TEXT` | ISO-8601 UTC |

## CRUD Functions (`kaits/db.py`)

| Function | Purpose |
|---|---|
| `init_db(db_path)` | Create tables, indexes, and trigger if they do not exist. Idempotent. |
| `save_agent(agent, db_path)` | Upsert an agent by name (`INSERT … ON CONFLICT DO UPDATE`). Returns the DB `id`. |
| `load_agent_by_name(name, db_path)` | Fetch one agent. Returns `None` if not found. |
| `load_all_agents_from_db(db_path)` | Fetch all agents as `{name: AgentDefinition}`. |
| `delete_agent(name, db_path)` | Delete by name. Returns `True` if a row was removed. |
| `save_message(agent, role, content, db_path)` | Append one message row. |
| `load_histories(db_path)` | Return all messages grouped by agent: `{agent: [{role, content}]}`. |
| `seed_agents_from_yaml(db_path, agents_dir)` | If the agents table is empty, load all `agents/*.yaml` files and persist them. Returns the count seeded (0 if table was already populated). |

Each function opens its own connection and closes it on exit, making them safe to call via `asyncio.to_thread` from Reflex event handlers.

## YAML Seed Flow

```
app startup (on_load)
    ├── init_db()           # ensure schema exists
    ├── seed_agents_from_yaml()   # no-op if agents table is non-empty
    ├── load_all_agents_from_db() # load into ChatState._agents
    └── load_histories()    # restore conversation history into ChatState.histories
```

After first run, `agents/*.yaml` files are no longer consulted. Edits to YAML files do not affect a running instance. To reset to YAML defaults: delete `kaits.db` and restart.

## Write-Through Pattern

State mutations that affect agent data (XP awards, new agents from the creator) are persisted immediately after the in-memory update:

```python
# In ChatState.send_message — award XP then persist
_, new_level = award_xp(agent, xp_amount)
await asyncio.to_thread(save_agent, agent, self._db_path)
```

`asyncio.to_thread` keeps the synchronous sqlite3 calls off the async event loop. The DB path is injected via `_db_path` (a private Reflex state var) so tests can point at an in-memory or temp-file database without monkeypatching.

# API Reference

Quick navigational reference for the key modules in `kaits/`. For full source, read the inline docstrings. This is not exhaustive — it surfaces the most important entry points.

## `kaits/agents.py` — Agent definition

| Symbol | Kind | Purpose |
|---|---|---|
| `AgentDefinition` | dataclass | Complete agent record. Fields: `name`, `role`, `goal`, `level`, `xp`, `skills`, `tools`, `autonomy`, `system_prompt`, `model_provider`, `model_name`, `model_base_url`, `traits`, `dispositions`, `guidelines`, `id` |
| `VALID_LEVELS` | constant | `("junior", "mid", "senior", "principal")` |
| `VALID_AUTONOMY` | constant | `("supervised", "guided", "autonomous")` |
| `validate_agent_data(data)` | function | Validate a raw dict. Returns `list[str]` of errors (empty = valid) |
| `parse_agent_yaml(data)` | function | Parse a raw YAML dict into `AgentDefinition` |
| `agent_to_db_row(agent)` | function | Serialize to a dict ready for SQLite insertion (JSON-encodes lists) |
| `agent_from_db_row(row)` | function | Deserialize from a `sqlite3.Row` |
| `load_all_agents(agents_dir)` | function | Load all `*.yaml` files from `agents/`; returns `{name: AgentDefinition}` |

## `kaits/db.py` — Persistence layer

| Symbol | Kind | Purpose |
|---|---|---|
| `init_db(db_path)` | function | Create schema idempotently (tables, indexes, trigger) |
| `save_agent(agent, db_path)` | function | Upsert agent by name; returns DB row `id` |
| `load_agent_by_name(name, db_path)` | function | Fetch one agent or `None` |
| `load_all_agents_from_db(db_path)` | function | Fetch all agents as `{name: AgentDefinition}` |
| `delete_agent(name, db_path)` | function | Delete by name; returns `True` if deleted |
| `save_message(agent, role, content, db_path)` | function | Append a message row |
| `load_histories(db_path)` | function | Return `{agent: [{role, content}]}` for all agents |
| `seed_agents_from_yaml(db_path, agents_dir)` | function | One-time seed from YAML if agents table is empty |
| `Message` | dataclass | `id`, `agent`, `role`, `content`, `created_at` |

## `kaits/providers.py` — LLM provider abstraction

| Symbol | Kind | Purpose |
|---|---|---|
| `Provider` | ABC | Abstract base. Single method: `stream(*, model, system, messages, max_tokens)` → `AsyncIterator[str]` |
| `AnthropicProvider` | class | Streams via Anthropic Messages API (official SDK) |
| `OpenAIProvider` | class | Streams via OpenAI-compatible Chat Completions endpoint (httpx SSE). Accepts custom `base_url` for vLLM/Ollama |
| `get_provider(provider_name, base_url)` | function | Factory. Accepts `"anthropic"`, `"openai"`, `"openai-compatible"`. Raises `ProviderError` for unknown names |
| `ProviderError` | exception | Human-readable error; displayed directly in the chat UI |

## `kaits/progression.py` — XP and leveling

| Symbol | Kind | Purpose |
|---|---|---|
| `LEVEL_THRESHOLDS` | constant | XP required per level: `{junior:0, mid:100, senior:500, principal:2000}` |
| `LEVEL_GATES` | constant | `{level: LevelGate}` — max tools, allowed autonomy, allowed model prefixes, max context |
| `LevelGate` | dataclass | `max_tools`, `allowed_autonomy`, `allowed_models`, `max_context_tokens` |
| `award_xp(agent, amount)` | function | Adds XP and auto-promotes. Returns `(updated_agent, new_level_or_None)`. Does NOT persist |
| `check_promotion(agent)` | function | Returns the new level string if the agent qualifies, else `None` |
| `check_gate_violations(agent)` | function | Returns `list[str]` of violations for the agent's current config vs. its level gates |
| `xp_progress(agent)` | function | Fraction toward next level (0.0–1.0) |
| `xp_for_next_level(agent)` | function | XP threshold for next level, or `None` if at max |
| `get_gate(level)` | function | Return `LevelGate` for a level string |
| `xp_for_action(action)` | function | Lookup XP reward by action name (`"message_completed"`, `"task_completed"`, `"quality_bonus"`) |
| `progression_summary(agent)` | function | Build a UI-ready summary dict |

## `kaits/config.py` — Configuration

| Symbol | Kind | Purpose |
|---|---|---|
| `Settings` | dataclass | All config with defaults. Fields: `app_name`, `db_path`, `log_level`, `log_dir`, `log_file_enabled`, `default_model_provider`, `default_model_name`, `anthropic_api_key`, `openai_api_key` |
| `Settings.from_env()` | classmethod | Construct from env vars (uppercase field names). Layering: defaults → `.env` → env vars |
| `settings` | singleton | Module-level `Settings` instance — import this everywhere |
| `setup_logging()` | function | Configure `logging.dictConfig`: console handler always on; rotating JSON file handler when `LOG_FILE_ENABLED=1` |

## `kaits/state/chat.py` — Chat state

| Symbol | Kind | Purpose |
|---|---|---|
| `ChatState` | `rx.State` | Main application state |
| `ChatState.on_load` | event handler | Init DB → seed → load agents + histories (runs on page load) |
| `ChatState.send_message(form_data)` | event handler | Append user message, stream provider response, persist, award XP |
| `ChatState.select_agent(name)` | event handler | Switch active agent (whitelist-validated) |
| `ChatState.start_listening` | event handler | Trigger browser STT via `rx.call_script` |
| `ChatState.handle_voice_input(transcript)` | event handler | Receive STT transcript and forward to `send_message` |
| `ChatState.toggle_voice` | event handler | Toggle TTS output |
| `ChatState.dismiss_promotion` | event handler | Clear `promotion_toast` |
| `ChatState.agents_list` | computed var | All agents as serialisable dicts with live `status` |
| `ChatState.current_agent_def` | computed var | Selected agent's profile dict |
| `ChatState.messages` | computed var | Current agent's conversation list |

## `kaits/state/creator.py` — Creator state

| Symbol | Kind | Purpose |
|---|---|---|
| `CreatorState` | `rx.State` | Character creator wizard state |
| `CreatorState.open_creator` | event handler | Open dialog and reset all fields |
| `CreatorState.next_step` | event handler | Validate current step then advance |
| `CreatorState.prev_step` | event handler | Go back one step |
| `CreatorState.create_agent` | event handler | Validate, persist to DB, reload agents in `ChatState` |
| `CreatorState.review_summary` | computed var | Form field summary for the review step |
| `CreatorState.gate_warnings` | computed var | Gate violations for in-progress agent config |

## `kaits/components/agent_card.py`

| Symbol | Kind | Purpose |
|---|---|---|
| `agent_card(agent)` | component function | Renders one sidebar agent card from a `dict[str, str]`. Accepts an element of `ChatState.agents_list` |

## `kaits/components/chat.py`

| Symbol | Kind | Purpose |
|---|---|---|
| `chat_panel()` | component function | Full chat area: personality header, message list, promotion toast, input bar |

## `kaits/components/creator.py`

| Symbol | Kind | Purpose |
|---|---|---|
| `character_creator_dialog()` | component function | 4-step wizard dialog for creating a new agent |

# Project Structure

kaits follows a clean separation between agent definitions, application source code, documentation, and operational context. Here is the top-level layout:

```
/workspace/
├── context/             # Operational context (backlog, decisions, projects)
├── kaits/               # Python application package
│   ├── components/      # Reflex UI components
│   ├── data/            # Seed data and config (YAML)
│   │   ├── agents/      # YAML agent definitions (seed data)
│   │   ├── templates/   # YAML process template definitions
│   │   ├── triggers/    # YAML lifecycle trigger definitions
│   │   └── company.yaml # Company profile — name, mission, departments
│   ├── state/           # Reflex state management modules
│   ├── agents.py        # AgentDefinition dataclass, YAML loader, validation
│   ├── autonomy.py      # Autonomy boundary enforcement
│   ├── budget.py        # Token cost tracking, budget caps, aggregation
│   ├── company.py       # Company profile — org context injected into prompts
│   ├── config.py        # Settings dataclass — centralized configuration
│   ├── db.py            # SQLite CRUD functions (agents, messages, tasks, events)
│   ├── event_log.py     # Append-only SQLite event store
│   ├── handoff.py       # Agent-to-agent handoff protocol
│   ├── heartbeat.py     # Heartbeat scheduler — cron-driven agent ticks
│   ├── hooks.py         # Lifecycle hooks — trigger→action chains
│   ├── kaits.py         # Main app entry point — pages, routing, layout
│   ├── materializer.py  # Event log → human-readable file sync
│   ├── process_templates.py  # Process template model, registry, apply
│   ├── progression.py   # XP/leveling engine
│   ├── projects.py      # Project model — task containers with lifecycle
│   ├── providers.py     # LLM provider abstraction (Anthropic, OpenAI, compatible)
│   ├── routing.py       # Department-based task routing
│   ├── skill_tree.py    # Skill tree model and role-based trees
│   ├── standing_tasks.py # Recurring duties for heartbeat agents
│   ├── task_tree.py     # Hierarchical task tree operations
│   ├── tasks.py         # TaskDefinition dataclass, lifecycle, CRUD
│   └── watchdog.py      # Process Watchdog agent
├── docs/                # MkDocs documentation source
│   ├── architecture/
│   ├── contributing/
│   ├── concepts/
│   ├── guide/
│   ├── how-to/
│   ├── reference/
│   ├── roadmap/
│   └── assets/          # Diagrams, images, videos
├── assets/              # Reflex static assets (icons, manifest, service worker)
├── pyproject.toml       # Python project config (uv / PEP 517)
├── rxconfig.py          # Reflex configuration
└── mkdocs.yml           # Documentation site config
```

## kaits/data/

Seed data and configuration files loaded by the application at startup:

- **agents/** — YAML files that seed the database with agent definitions at first startup. Each file specifies the agent's name, role, level, goal, department, skills, system prompt, model configuration, tools, and autonomy level. After the first run, the database is the source of truth — edits to YAML files have no effect on a running instance.
- **templates/** — Process template definitions (feature development, bug fix, research spike workflows).
- **triggers/** — Lifecycle trigger definitions that fire deterministic actions on events.
- **company.yaml** — Company profile (name, mission, departments) injected into agent system prompts.

See [Agent Definitions](../guide/agent-definitions.md) for the full schema, and [Add a New Agent](../how-to/add-agent.md) for a step-by-step guide.

## kaits/

The Python application package. All application logic lives here.

### kaits/kaits.py

The main Reflex app entry point. Defines all page layouts and registers routes:
`/` (dashboard), `/chat`, `/tasks`, `/skills`, `/projects`, `/settings`. Applies the global dark theme and global CSS animations.

### kaits/components/

Reusable Reflex UI components.

- **`agent_card.py`** — Renders a single agent's profile card in the sidebar. Displays name, role, level badge (colour-coded by seniority), XP progress bar, live status indicator, goal, personality preview, and skills.
- **`chat.py`** — The full chat interface: a scrollable message history with per-role bubble styling, Markdown rendering, and a form-based input field with voice controls.
- **`kpi_cards.py`** — Five KPI cards across the dashboard header: Agents, Active Tasks, Done Today, Needs Review, and System Health.
- **`task_flow.py`** — Kanban-style pipeline columns (Draft → Active → Executing → Review → Done) with task cards showing priority, target, and review flags.
- **`office_floorplan.py`** — PixiJS WebGL virtual office floor plan with rooms and agent dots positioned by department.
- **`activity_feed.py`** — Scrollable event feed from the event log with color-coded event types.
- **`heartbeat_panel.py`** — Right-sidebar panel showing recent heartbeat ticks and queue depth.
- **`budget_panel.py`** — Right-sidebar panel showing total cost, call count, and active budget alerts.
- **`creator.py`** — Character creator dialog — a 4-step wizard (Identity → Personality → Configuration → Review) for creating and editing agents.
- **`settings_page.py`** — Settings page content: company profile, model config, budget caps, logging, API key validation, and system info.

### kaits/state/

Reflex state modules. Each defines an `rx.State` subclass:

- **`chat.py`** — `ChatState`: agent data, conversation histories, streaming, voice, XP awarding, sidebar collapse.
- **`dashboard.py`** — `DashboardState`: KPI aggregation, task pipeline, activity feed, floor plan positions.
- **`budget.py`** — `BudgetState`: cost aggregation from event log, daily trends, budget alert checks.
- **`settings.py`** — `SettingsState`: company profile form, model config, budget cap CRUD, API key validation.
- **`tasks.py`** — `TaskState`: task list, filters, detail panel, event timeline.
- **`creator.py`** — `CreatorState`: multi-step wizard form fields and gate validation.
- **`projects.py`** — `ProjectState`: project CRUD and overview.
- **`skill_tree.py`** — `SkillTreeState`: role-based skill tree loading and selection.
- **`notifications.py`** — `NotificationState`: attention badges for tasks needing human review.
- **`sync.py`** — `SyncState`: event log → file materializer sync status.

### kaits/budget.py

Token cost tracking and budget cap enforcement. Cost data is stored in `event_log` payloads using `json_extract` — no separate cost table. `aggregate_costs()`, `cost_by_agent()`, and `cost_trend_daily()` query costs at runtime. `check_budget_alerts()` compares actual spend against configured `BudgetCap` records.

### kaits/company.py

Company profile module. `CompanyProfile` holds `name`, `mission`, `departments`, and `description`. `to_prompt_section()` formats it as a Markdown system prompt section. `load_company_profile()` reads `kaits/data/company.yaml`. `set_company_profile()` updates the module singleton. The profile is loaded during dashboard `on_load` and applied to every agent's system prompt at execution time.

### kaits/process_templates.py

Process template system. `ProcessTemplate` defines a named workflow as an ordered list of `ProcessStep` records, each with a `target_role`, `description`, `expected_duration`, and `requires_review` flag. `apply_template()` resolves target roles through the department routing system and generates child `TaskDefinition` instances linked to a parent task via `parent_id`.

### kaits/hooks.py

Lifecycle hooks. `TriggerDefinition` describes a YAML-configured trigger (event, condition, action). The `TriggerRegistry` holds all loaded triggers. `activate_trigger()` fires the action chain and emits a `trigger_fired` event to the event log. Triggers are loaded from the `kaits/data/triggers/` directory at startup.

## docs/

MkDocs documentation source. The `mkdocs.yml` at the repo root defines the site structure, theme (Material for MkDocs), and navigation tree. Run `poe docs-serve` to preview locally at `http://localhost:8800`.

Documentation assets (diagrams, images, videos) live under `docs/assets/`, organised by type:

- `docs/assets/diagrams/` — Excalidraw sources and rendered PNGs
- `docs/assets/images/` — screenshots, photos, logos
- `docs/assets/videos/` — screen recordings, demos

## context/

Operational files used by the projectious.work agent team: backlog (`BACKLOG.md`), project registry (`PROJECTS.md`), design decisions (`DECISIONS.md`), daily standups (`STANDUPS.md`), and the principal profile (`OWNER.md`). Not shipped to end users.

## pyproject.toml

Python project configuration managed with [uv](https://docs.astral.sh/uv/). Declares runtime dependencies (`reflex`, `anthropic`, `pyyaml`, `python-dotenv`) and dev dependencies in `[dependency-groups]` (`ruff`, `pytest`, `pytest-asyncio`, `pytest-playwright`, `playwright`). Requires Python 3.13+.

## rxconfig.py

Reflex configuration file. Sets the app name (`kaits`), SQLite database URL (`sqlite:///kaits.db`), and disables the sitemap plugin. See [Configuration](../reference/configuration.md) for all options.

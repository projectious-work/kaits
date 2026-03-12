# Project Structure

kaits follows a clean separation between agent definitions, application source code, documentation, and operational context. Here is the top-level layout:

```
/workspace/
├── agents/              # YAML agent definitions
│   ├── assistant.yaml
│   ├── pm.yaml
│   └── researcher.yaml
├── kaits/               # Python application package
│   ├── components/      # Reflex UI components
│   │   ├── agent_card.py  # Agent card for the sidebar
│   │   └── chat.py        # Chat message list and input bar
│   ├── state/           # Reflex state management
│   │   └── chat.py        # ChatState: conversations, streaming, agent loading
│   ├── agents.py        # YAML agent definition loader
│   └── kaits.py         # Main app entry point and page layout
├── docs/                # MkDocs documentation source
│   ├── architecture/
│   ├── contributing/
│   ├── guide/
│   ├── how-to/
│   ├── reference/
│   ├── roadmap/
│   └── assets/          # Diagrams, images, videos
├── context/             # Operational context (backlog, decisions, projects)
├── assets/              # Reflex static assets (icons, images)
├── pyproject.toml       # Python project config (uv / PEP 517)
├── rxconfig.py          # Reflex configuration
└── mkdocs.yml           # Documentation site config
```

## agents/

YAML files that define every agent. Each file specifies the agent's name, role, level, goal, skills, system prompt, model configuration, tools, and autonomy level. The application loads these at startup — no code changes are needed to add or modify an agent.

See [Agent Definitions](../guide/agent-definitions.md) for the full schema, and [Add a New Agent](../how-to/add-agent.md) for a step-by-step guide.

## kaits/

The Python application package. All application logic lives here.

### kaits/agents.py

The agent definition loader. Reads every `*.yaml` file from the `agents/` directory using `load_all_agents()` and maps them into `AgentDefinition` dataclass instances. Called once at startup. Missing optional fields fall back to defaults — partial definitions do not crash the loader.

### kaits/kaits.py

The main Reflex app entry point. Defines the top-level page layout: a fixed sidebar (containing agent cards) and a main content area (the chat panel). Registers the single `index` route and applies the global dark theme.

### kaits/components/

Reusable Reflex UI components.

- **`agent_card.py`** — Renders a single agent's profile card in the sidebar. Displays name, role, level badge (colour-coded by seniority), XP, live status indicator, goal, and skills. Clicking a card selects that agent and opens its conversation.
- **`chat.py`** — The full chat interface: a scrollable message history with per-role bubble styling and Markdown rendering, plus a form-based input field with a send button. The input and button disable while a response is streaming.

### kaits/state/

Reflex state modules. Each module defines an `rx.State` subclass managing server-side state for a feature area.

- **`chat.py`** — `ChatState`: holds the selected agent name, per-agent conversation histories (`histories` dict), the `processing` flag, and the loaded agent definitions. Exposes computed vars for the current agent's messages and profile. Handles the `send_message` event with streaming via the Anthropic SDK.

## docs/

MkDocs documentation source. The `mkdocs.yml` at the repo root defines the site structure, theme (Material for MkDocs), and navigation tree. Run `poe docs-serve` to preview locally at `http://localhost:8800`.

Documentation assets (diagrams, images, videos) live under `docs/assets/`, organised by type:

- `docs/assets/diagrams/` — Excalidraw sources and rendered PNGs
- `docs/assets/images/` — screenshots, photos, logos
- `docs/assets/videos/` — screen recordings, demos

## context/

Operational files used by the projectious.work agent team: backlog (`BACKLOG.md`), project registry (`PROJECTS.md`), design decisions (`DECISIONS.md`), daily standups (`STANDUPS.md`), and the principal profile (`OWNER.md`). Not shipped to end users.

## assets/

Static assets served by Reflex directly (favicon, custom icons, etc.).

## pyproject.toml

Python project configuration managed with [uv](https://docs.astral.sh/uv/). Declares runtime dependencies (`reflex`, `anthropic`, `pyyaml`) and dev dependencies in `[dependency-groups]` (`ruff`, `pytest`, `pytest-asyncio`, `pytest-playwright`, `playwright`). Requires Python 3.13+.

## rxconfig.py

Reflex configuration file. Sets the app name (`kaits`), SQLite database URL (`sqlite:///kaits.db`), and disables the sitemap plugin. See [Configuration](../reference/configuration.md) for all options.

## mkdocs.yml

Documentation site configuration. Defines the navigation tree, Material theme settings (dark palette, search, admonitions), and enabled Markdown extensions.

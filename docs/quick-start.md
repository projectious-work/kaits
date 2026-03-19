# Quick Start

Get kaits running locally in under five minutes.

## Prerequisites

- **Python 3.13+** — kaits uses modern Python features and the `uv` lockfile is pinned to 3.13.
- **[uv](https://docs.astral.sh/uv/)** — the package manager used by kaits. Install with:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- **Anthropic API key** — the built-in agents use Claude. Get one at [console.anthropic.com](https://console.anthropic.com).

## Steps

### 1. Clone the repository

```bash
git clone https://github.com/projectious-work/kaits.git
cd kaits
```

### 2. Install dependencies

```bash
uv sync
```

This creates a virtual environment and installs all Python dependencies declared in `pyproject.toml` using the pinned `uv.lock`.

### 3. Set your API key

Create a `.env` file in the project root:

```bash
echo 'ANTHROPIC_API_KEY=your-key-here' > .env
```

kaits uses `python-dotenv` to load environment variables from `.env` at startup. The file is gitignored by default. You can also use `export ANTHROPIC_API_KEY="..."` in your shell if you prefer.

!!! tip "Multiple providers"
    For OpenAI or OpenAI-compatible providers, also set `OPENAI_API_KEY` in your `.env`. See [Environment Variables](reference/environment-variables.md) for all options.

### 4. Initialise Reflex

```bash
uv run reflex init
```

This sets up the Reflex runtime, creates the local SQLite database (`kaits.db`), and downloads the frontend assets. You only need to run this once.

### 5. Start the application

```bash
uv run reflex run
```

Reflex compiles the frontend and starts both the backend (FastAPI/WebSocket server) and the Next.js frontend. The first run takes a moment while frontend assets are built; subsequent starts are faster.

### 6. Open the dashboard

Navigate to [http://localhost:3000](http://localhost:3000) in your browser.

You should see the kaits dashboard: a row of KPI cards at the top (Agents, Active Tasks, Done Today, Needs Review, Health), a task flow pipeline or virtual office floor plan in the center, an activity feed below, and the agent sidebar on the left with three built-in agents: **assistant**, **pm**, and **researcher**.

### 7. Chat with an agent

1. Click **Chat** in the left navigation sidebar.
2. Click any agent card in the sidebar to select it.
3. Type a message in the input field at the bottom of the screen.
4. Press **Enter** or click **Send**.
5. Watch the response stream in, token by token.

### 8. Create your own agent

Click the **"New Agent"** button at the bottom of the sidebar to open the character creator — a 4-step wizard that walks you through identity, personality, model configuration, and review. No YAML editing or restarts needed.

That is it. You are now running a local AI agent orchestrator.

## Next Steps

- [Character Creator](guide/character-creator.md) — create agents with the guided wizard.
- [Model Configuration](guide/model-configuration.md) — switch models or configure providers.
- [Dashboard](guide/dashboard.md) — understand the full dashboard layout and features.
- [Chat Interface](guide/chat-interface.md) — details on streaming, history, and keyboard shortcuts.

## Troubleshooting

**"Error: ..." appears in the chat instead of a response**

The most common cause is a missing or invalid `ANTHROPIC_API_KEY`. Verify the environment variable is set in the same shell where you ran `reflex run`:

```bash
echo $ANTHROPIC_API_KEY
```

If it is empty, export it and restart `reflex run`.

**The page is blank or shows a Reflex error**

Run `uv run reflex init` again to ensure the frontend assets are fully initialised. If the problem persists, delete the `.web/` directory and re-run `reflex init`.

**Port 3000 is already in use**

Stop whatever is using port 3000, or start kaits on a different port:

```bash
uv run reflex run --frontend-port 3001
```

**`uv sync` fails**

Confirm you have Python 3.13+ installed and that `uv` is on your `PATH`. Run `python3 --version` and `uv --version` to check.

**Changes to `agents/*.yaml` have no effect**

YAML files are seed data — they are only read when the agents table in the database is empty (first startup). After that, the database is the source of truth. Use the character creator UI to add or modify agents, or delete `kaits.db` to re-seed from YAML.

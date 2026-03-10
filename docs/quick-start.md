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

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

Add this to your shell profile (`.bashrc`, `.zshrc`, etc.) to avoid re-entering it each session.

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

You should see the kaits dashboard with three agent cards in the left sidebar: **assistant**, **pm**, and **researcher**.

### 7. Chat with an agent

1. Click any agent card to select it.
2. Type a message in the input field at the bottom of the screen.
3. Press **Enter** or click **Send**.
4. Watch the response stream in, token by token.

That is it. You are now running a local AI agent orchestrator.

## Next Steps

- [Agent Definitions (YAML)](guide/agent-definitions.md) — learn the agent YAML schema and add your own agents.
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

Agent definitions are loaded at startup. Stop and restart `reflex run` after editing any YAML file.

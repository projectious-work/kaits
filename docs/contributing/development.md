# Development Setup

## Prerequisites

- **Python 3.13+** and [uv](https://docs.astral.sh/uv/) (the project's package manager)
- An **Anthropic API key** — get one at [console.anthropic.com](https://console.anthropic.com)
- **Git**

The recommended approach is to use the provided dev container, which pre-installs all dependencies and tools. Any container-compatible environment works: VS Code Dev Containers, GitHub Codespaces, or the Dev Container CLI.

## Option A — Dev Container (recommended)

1. Clone the repository:

    ```bash
    git clone https://github.com/projectious-work/kaits.git
    cd kaits
    ```

2. Open in VS Code and select **Reopen in Container** when prompted, or use the Dev Container CLI:

    ```bash
    devcontainer up --workspace-folder .
    ```

3. The container installs all dependencies automatically. Skip to the "Running the App" section.

See [Run with Docker](../how-to/docker.md) for more detail on the dev container setup.

## Option B — Local Setup

1. Clone the repository:

    ```bash
    git clone https://github.com/projectious-work/kaits.git
    cd kaits
    ```

2. Install Python 3.13+ and uv if not already installed:

    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```

3. Install project dependencies:

    ```bash
    uv sync
    ```

## Running the App

4. Set your Anthropic API key:

    ```bash
    export ANTHROPIC_API_KEY=sk-ant-...
    ```

    Add this to your shell profile (`~/.zshrc`, `~/.bashrc`) or a `.env` file to persist it across sessions.

5. Initialise Reflex (first run only) and start the development server:

    ```bash
    uv run reflex init
    uv run reflex run
    ```

    The app is available at `http://localhost:3000`. The backend runs at `http://localhost:8000`.

## Running the Documentation Site

```bash
uv run mkdocs serve
```

The documentation site is available at `http://localhost:8001` (or the port shown in the terminal). It hot-reloads when you edit any file under `docs/`.

## Linting

```bash
uv run ruff check
```

Fix auto-fixable issues:

```bash
uv run ruff check --fix
```

All PRs must pass the ruff check before merging.

## Tests

```bash
uv run pytest
```

## Notes

- **Container rebuilds** — If you install system packages inside a running dev container (e.g. `apt-get install some-tool`), add them to `.devcontainer/Dockerfile` before the next rebuild. Ephemeral installs are lost when the container is rebuilt. The rule: if you install it, make it persistent in the Dockerfile.
- **Agent definitions** — Agents are loaded from the `agents/` directory at startup. Adding or modifying a YAML file requires restarting `reflex run` to take effect.
- **Database** — Conversation history is stored in `kaits.db` (SQLite) in the project root. Delete this file to reset all conversation history to a clean state.

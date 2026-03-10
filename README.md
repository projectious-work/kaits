# kaits

**The RPG for your AI agent team.**

<!-- Badges -->
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![Built with Reflex](https://img.shields.io/badge/built%20with-Reflex-purple.svg)](https://reflex.dev)

---

<!-- TODO: Replace with actual screenshot once dashboard is running -->
> **Visual Preview** — screenshot coming soon.

## Key Features

- **Conversational agents** — chat with any agent in real time, with streamed responses
- **RPG-style progression** — agents have roles, skills, levels, and XP that grow through task completion
- **YAML-defined agents** — version-controllable agent definitions with role, skills, model, and autonomy settings
- **Multi-model support** — designed for Claude, OpenAI, and self-hosted models (vLLM, Ollama)
- **Configurable autonomy** — supervised, guided, or autonomous modes per agent and task
- **Hierarchical tasks** — directory-tree task structure with automatic decomposition
- **Web dashboard** — Reflex-powered UI with agent cards, profiles, and chat interface

## Getting Started

### Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- An [Anthropic API key](https://console.anthropic.com/)

### Installation

```bash
# Clone the repository
git clone https://github.com/projectious-work/kaits.git
cd kaits

# Install dependencies
uv sync

# Set your API key
export ANTHROPIC_API_KEY="your-key-here"

# Initialize and run
uv run reflex init
uv run reflex run
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Dev Container

This project includes a dev container configuration. Open in VS Code with the
Dev Containers extension, or use any compatible tool.

## Usage

### Chat with an agent

Click any agent card in the sidebar to start a conversation. Each agent has its
own role, personality, and conversation history.

### Agent definitions

Agents are defined in `agents/*.yaml`. Example:

```yaml
name: researcher
role: Researcher
level: junior
xp: 0
goal: Find, analyse, and synthesise information on any given topic.
skills:
  - web_research
  - analysis
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
autonomy: guided
```

## Configuration

| Environment Variable | Description | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key for Claude models | (required) |

See `rxconfig.py` for Reflex-specific settings.

## Documentation

Full documentation: **coming soon** (MkDocs Material site under `docs/`).

```bash
# Build and serve docs locally
uv run mkdocs serve
```

## Contributing

Contributions are welcome. See the [Contributing Guide](docs/contributing/index.md)
for details.

## License

MIT — see [LICENSE](LICENSE) for details.

---

Built by [projectious.work](https://projectious.work) — an AI-native IT consultancy.

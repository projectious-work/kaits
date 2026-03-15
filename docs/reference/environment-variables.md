# Environment Variables

kaits uses a hierarchical configuration system: built-in defaults, overridden by a `.env` file, overridden by shell environment variables. Variable names are the uppercase versions of the `Settings` dataclass field names in `kaits/config.py`.

## .env File

Place a `.env` file in the project root to set values without exporting shell variables:

```bash title=".env"
ANTHROPIC_API_KEY=sk-ant-...
LOG_LEVEL=DEBUG
DB_PATH=kaits.db
```

The file is loaded automatically at startup via `python-dotenv`. Variables already set in the shell environment take precedence — the `.env` file does **not** override existing env vars.

!!! warning "Never commit `.env` to version control"
    Add `.env` to `.gitignore`. Use your platform's secret management (Docker secrets, Kubernetes Secrets, AWS Secrets Manager) in production deployments.

## All Variables

### API Keys

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | _(none)_ | Required to use Anthropic models (Claude Haiku, Sonnet, Opus). The application starts without it, but any chat request to an Anthropic-backed agent will fail with an authentication error. |
| `OPENAI_API_KEY` | _(none)_ | Required to use OpenAI models (GPT-4o-mini, GPT-4o) or any OpenAI-compatible endpoint. Leave unset if you only use Anthropic. |

### Application

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `kaits` | Application name used in log file names and internal identifiers. Rarely needs changing. |
| `DB_PATH` | `kaits.db` | Path to the SQLite database file. Can be absolute or relative to the working directory. Change this to place the database on a mounted volume in container deployments. |

### Model Defaults

| Variable | Default | Description |
|---|---|---|
| `DEFAULT_MODEL_PROVIDER` | `anthropic` | Provider used when creating a new agent via the character creator before the user selects one. Valid values: `anthropic`, `openai`. |
| `DEFAULT_MODEL_NAME` | `claude-haiku-4-5-20251001` | Model name pre-filled in the character creator. Must be a valid model for the default provider. |

### Logging

| Variable | Default | Description |
|---|---|---|
| `LOG_LEVEL` | `INFO` | Minimum log severity for the console handler. Valid values: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`. Set to `DEBUG` during development for verbose output. |
| `LOG_FILE_ENABLED` | _(off)_ | Enable the rotating JSON log file. Set to `1`, `true`, or `yes` to activate. Disabled by default to avoid triggering Reflex's filesystem watcher during development. |
| `LOG_DIR` | `logs` | Directory where the rotating JSON log file is written. Created automatically if it does not exist. Only relevant when `LOG_FILE_ENABLED` is set. |

!!! note "Log file format"
    When file logging is enabled, logs are written as JSON lines (`.jsonl`) to `<LOG_DIR>/<APP_NAME>.jsonl`. Files rotate at 1 MB with 3 backups retained. The console handler always uses a human-readable format regardless of file logging settings.

## Precedence Order

```
Shell environment variables   ← highest priority
    ↑
.env file values
    ↑
Built-in defaults in Settings ← lowest priority
```

This means you can set a baseline in `.env` and override individual values in your shell or CI environment without modifying the file.

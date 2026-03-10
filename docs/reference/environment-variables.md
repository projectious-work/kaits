# Environment Variables

kaits reads configuration from environment variables at runtime. Set these in your shell before starting the application, or manage them via your process manager or container orchestrator.

## Current Variables

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Your Anthropic API key. All built-in agents use the Anthropic Claude API. The application will start without this key, but any chat request will return an API authentication error. |

### Setting `ANTHROPIC_API_KEY`

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

For persistent configuration, add the export to your shell profile:

```bash
# ~/.zshrc or ~/.bashrc
export ANTHROPIC_API_KEY="sk-ant-..."
```

Then reload your profile (`source ~/.zshrc`) or open a new terminal before running `reflex run`.

The key is read in `kaits/state/chat.py` via `os.environ.get("ANTHROPIC_API_KEY", "")` on each streaming request.

## Planned Variables

The following variables are not yet implemented but are planned for future phases:

| Variable | Phase | Description |
|---|---|---|
| `OPENAI_API_KEY` | Phase 1 | API key for OpenAI models. Required when any agent uses `provider: openai`. |
| `KAITS_LOG_LEVEL` | Phase 1 | Application log verbosity. Expected values: `DEBUG`, `INFO`, `WARNING`, `ERROR`. Default will be `INFO`. |
| `KAITS_AGENTS_DIR` | Phase 1 | Override the path to the `agents/` directory. Useful for mounting agent definitions from an external volume in container deployments. |
| `DATABASE_URL` | Phase 1 | Override the database connection string set in `rxconfig.py`. Allows injecting credentials at runtime without modifying the config file. |

## Security Notes

- Never commit API keys to version control. Add `.env` to `.gitignore` if you use a dotenv file.
- In containerised or cloud deployments, use your platform's secret management (Docker secrets, Kubernetes Secrets, AWS Secrets Manager, etc.) rather than plain environment variables where possible.
- `ANTHROPIC_API_KEY` is passed directly to the Anthropic SDK. Treat it with the same care as a database password.
- Phase 2 will introduce SOPS + age-based secrets management, making it safe to manage secrets in version control in encrypted form. Until then, environment variables are the recommended approach.

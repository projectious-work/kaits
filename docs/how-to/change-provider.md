# Change LLM Provider

## Current Support

In Phase 0, only the **Anthropic** provider is supported. The backend abstraction is designed for future providers, but only Anthropic API calls are wired up in the current codebase.

## Changing the Model (Anthropic)

To use a different Anthropic model, edit the `model` section of the agent's YAML file:

```yaml
model:
  provider: anthropic
  model: claude-opus-4-5-20251001   # ← change this
```

Any valid Anthropic model slug works. Restart `reflex run` for the change to take effect. No code change is required.

### Suggested Models by Agent Level

The intended pattern (enforced in Phase 2) is to match model quality to agent level. Until then, selection is manual:

| Level | Suggested model | Notes |
|---|---|---|
| `junior` | `claude-haiku-4-5-20251001` | Fast, cost-efficient; good for high-volume tasks |
| `mid` | `claude-sonnet-4-5-20251001` | Balanced capability and cost |
| `senior` | `claude-opus-4-5-20251001` | High capability; reserve for complex reasoning |
| `principal` | `claude-opus-4-5-20251001` | Highest available; use sparingly |

## Future: OpenAI and Self-Hosted Models

Phase 1 will add support for additional providers. The agent YAML fields `model.provider` and `model.model` are already designed for this:

```yaml
# OpenAI (Phase 1)
model:
  provider: openai
  model: gpt-4o

# Self-hosted via vLLM or Ollama (OpenAI-compatible API) (Phase 1)
model:
  provider: openai-compatible
  model: mistral-7b-instruct
  base_url: http://localhost:11434/v1
```

The design goal (DEC-003, DEC-007) is that swapping a provider requires only a YAML change — no application code modifications. A provider registry maps provider names to client implementations. This means you can mix providers across agents: one agent on Claude, another on GPT-4o, another on a local Ollama model.

Self-hosted models (vLLM on a cloud GPU, local Ollama) are planned for agents that handle sensitive data that should not leave the local environment, or for cost reduction at scale.

## Required Environment Variables

| Provider | Environment variable |
|---|---|
| `anthropic` | `ANTHROPIC_API_KEY` |
| `openai` | `OPENAI_API_KEY` (Phase 1) |
| `openai-compatible` | None required (configurable via `base_url`) |

See [Environment Variables](../reference/environment-variables.md) for setup instructions.

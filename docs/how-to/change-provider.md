# Change LLM Provider

kaits supports three provider types: **Anthropic**, **OpenAI**, and any **OpenAI-compatible** endpoint (vLLM, Ollama, and similar). All three are fully implemented. Swapping a provider requires only a configuration change — no code modification.

## Using Anthropic

Anthropic is the default provider. Set your API key:

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

Or add it to a `.env` file at the project root:

```
ANTHROPIC_API_KEY=your-key-here
```

Agent configuration:

```yaml
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001   # or sonnet / opus
```

### Suggested Models by Agent Level

Match model quality to agent level — the character creator enforces this at the gate level, and you can verify alignment manually:

| Level | Suggested model | Notes |
|---|---|---|
| `junior` | `claude-haiku-4-5-20251001` | Fast, cost-efficient; good for high-volume tasks |
| `mid` | `claude-sonnet-4-5-20251001` | Balanced capability and cost |
| `senior` | `claude-opus-4-5-20251001` | High capability; reserve for complex reasoning |
| `principal` | `claude-opus-4-5-20251001` | Highest available; use sparingly |

## Switching to OpenAI

Set your OpenAI API key:

```bash
export OPENAI_API_KEY="your-key-here"
```

Update the agent's model block:

```yaml
model:
  provider: openai
  model: gpt-4o
```

Any model available on the OpenAI Chat Completions API works. The `base_url` field is not needed for the official OpenAI endpoint — it defaults to `https://api.openai.com/v1`.

## Switching to a Self-Hosted Model (Ollama, vLLM)

Self-hosted providers expose an OpenAI-compatible endpoint. Use `provider: openai-compatible` and set `base_url` to point at your server. No API key is required for most local deployments.

### Ollama

Start Ollama with your chosen model, then configure the agent:

```yaml
model:
  provider: openai-compatible
  model: llama3.2          # or any model you have pulled
  base_url: http://localhost:11434/v1
```

Pull a model if you have not already:

```bash
ollama pull llama3.2
```

### vLLM on a Cloud GPU

```yaml
model:
  provider: openai-compatible
  model: mistral-7b-instruct
  base_url: http://your-gpu-server:8000/v1
```

vLLM serves the OpenAI Chat Completions API out of the box. Point `base_url` at your instance's `/v1` path.

!!! note
    If your self-hosted endpoint requires authentication, set `OPENAI_API_KEY` in your environment and it will be sent automatically as a Bearer token.

## Mixing Providers Across Agents

Agents pick up their own model block independently, so you can run different providers side by side:

```yaml
# agents/assistant.yaml — Anthropic for general assistant
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001

# agents/researcher.yaml — OpenAI for research tasks
model:
  provider: openai
  model: gpt-4o

# agents/local_coder.yaml — Ollama for code, no API cost
model:
  provider: openai-compatible
  model: codellama
  base_url: http://localhost:11434/v1
```

## How to Apply Changes

The primary way to update an agent's model is through the **character creator UI** (Configuration step). Changes persist to the database immediately — no restart needed.

Alternatively, edit the YAML file and restart kaits. YAML files are seed data that populate an empty database at startup; they will not override data already saved in the database.

## Required Environment Variables

| Provider | Variable | Required |
|---|---|---|
| `anthropic` | `ANTHROPIC_API_KEY` | Yes |
| `openai` | `OPENAI_API_KEY` | Yes |
| `openai-compatible` | `OPENAI_API_KEY` | No (only if endpoint is secured) |

See [Environment Variables](../reference/environment-variables.md) for full setup instructions.

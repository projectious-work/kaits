# Model Configuration

Each agent specifies its own model. This means different agents in the same kaits instance can run on different providers or model tiers simultaneously — a cost-efficient model for routine tasks, a more capable model for complex reasoning.

## Per-Agent Model Block

Model configuration lives inside the agent definition under the `model` key:

```yaml
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
```

`provider` identifies the API backend. `model` is the model identifier string exactly as the provider's API expects it. For self-hosted and OpenAI-compatible endpoints, add `base_url`:

```yaml
model:
  provider: openai-compatible
  model: mistral-7b-instruct
  base_url: http://localhost:11434/v1
```

See [Agent YAML Schema](../reference/agent-schema.md) for the full field reference.

## Supported Providers

### Anthropic

Uses the official Anthropic Python SDK. Set your API key before starting kaits:

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

Or add it to your `.env` file at the project root:

```
ANTHROPIC_API_KEY=your-key-here
```

The key is loaded at startup by `kaits/config.py` via `python-dotenv`. Any model available through the Anthropic Messages API can be used:

| Model | Identifier | Recommended use |
|---|---|---|
| Claude Haiku 4.5 | `claude-haiku-4-5-20251001` | Fast, cost-efficient; good for routine tasks and junior agents |
| Claude Sonnet 4.5 | `claude-sonnet-4-5-20251001` | Balanced capability and cost; good for mid-level agents |
| Claude Opus 4 | `claude-opus-4-5-20251001` | Highest capability; reserve for complex reasoning and senior/principal agents |

### OpenAI

Uses the OpenAI Chat Completions API via httpx (no `openai` package required). Set your API key:

```bash
export OPENAI_API_KEY="your-key-here"
```

Then configure the agent:

```yaml
model:
  provider: openai
  model: gpt-4o
```

| Model | Identifier | Recommended use |
|---|---|---|
| GPT-4o Mini | `gpt-4o-mini` | Fast, cost-efficient; suitable for junior and mid agents |
| GPT-4o | `gpt-4o` | High capability; suitable for senior agents |
| o1 | `o1` | Reasoning-optimised; suitable for principal agents |

### Self-Hosted (OpenAI-Compatible)

Providers such as [vLLM](https://github.com/vllm-project/vllm) and [Ollama](https://ollama.com/) expose an OpenAI-compatible Chat Completions endpoint. Use `provider: openai-compatible` and set `base_url` to point at your local or private instance:

```yaml
# Ollama running locally
model:
  provider: openai-compatible
  model: llama3.2
  base_url: http://localhost:11434/v1

# vLLM on a cloud GPU
model:
  provider: openai-compatible
  model: mistral-7b-instruct
  base_url: http://your-server:8000/v1
```

No API key is required for most local deployments. If the endpoint is secured, set `OPENAI_API_KEY` and it will be sent automatically.

!!! note
    All three providers use the same streaming interface internally (`get_provider(name, base_url)` in `kaits/providers.py`). Swapping a provider requires only a YAML change — no code modification.

## Model Quality and Agent Level

The RPG-inspired leveling system (junior → mid → senior → principal) gates model quality by earned trust. Model gating is **enforced at runtime**: the character creator prevents assigning high-tier models to lower-level agents, and the backend validates assignments on save.

| Level | XP threshold | Allowed model tier |
|---|---|---|
| `junior` | 0 | Cost-efficient (Haiku, GPT-4o Mini, small local models) |
| `mid` | 100 | Mid-tier (Sonnet, GPT-4o) |
| `senior` | 500 | High-capability (Opus, GPT-4o, frontier local models) |
| `principal` | 2000 | Any model |

This creates natural cost discipline — you do not pay for a powerful model until the agent has demonstrated it warrants one.

Suggested alignment:

| Level | Anthropic | OpenAI |
|---|---|---|
| `junior` | `claude-haiku-4-5-20251001` | `gpt-4o-mini` |
| `mid` | `claude-sonnet-4-5-20251001` | `gpt-4o` |
| `senior` | `claude-opus-4-5-20251001` | `gpt-4o` |
| `principal` | `claude-opus-4-5-20251001` | `o1` |

## Changing an Agent's Model

The primary way to change an agent's model is through the **character creator UI** (Configuration step). Changes are saved to the database immediately.

Alternatively, edit the agent's YAML seed file. Note that YAML files are seed data — they only populate an empty database at startup. Edits to YAML will not override data already in the database. Use the UI for live changes.

See [Change LLM Provider](../how-to/change-provider.md) for a step-by-step how-to.

## Cost Awareness

Each agent runs its full conversation history through the API on every message — there is no summarisation or truncation in the current release. Longer conversations accumulate more tokens per request. Choose cost-efficient models for agents that handle high-volume or exploratory conversations, and reserve expensive models for agents where output quality is critical.

!!! tip
    Self-hosted models (Ollama, vLLM) eliminate per-token API costs for agents handling sensitive or high-volume workloads. A junior agent on a local `llama3.2` costs nothing to run continuously.

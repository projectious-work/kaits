# Model Configuration

Each agent specifies its own model. This means different agents in the same kaits instance can run on different providers or model tiers simultaneously — a cost-efficient model for routine tasks, a more capable model for complex reasoning.

## Per-Agent Model Block

Model configuration lives inside the agent's YAML definition under the `model` key:

```yaml
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
```

`provider` identifies the API backend. `model` is the model identifier string exactly as the provider's API expects it.

See [Agent YAML Schema](../reference/agent-schema.md) for the full field reference.

## Supported Providers

### Anthropic (current)

All three built-in agents use Anthropic's Claude API. Set your API key before starting kaits:

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

The key is read from the environment at runtime by `kaits/state/chat.py`. No config file change is needed. See [Environment Variables](../reference/environment-variables.md) for details.

Any model available through the Anthropic Messages API can be used:

| Model | Identifier | Recommended use |
|---|---|---|
| Claude Haiku 4.5 | `claude-haiku-4-5-20251001` | Fast, cost-efficient; good for routine tasks and junior agents |
| Claude Sonnet 4.5 | `claude-sonnet-4-5-20251001` | Balanced capability and cost; good for mid-level agents |
| Claude Opus 4 | `claude-opus-4-5-20251001` | Highest capability; reserve for complex reasoning and senior/principal agents |

### Future Providers

The following providers are planned but not yet implemented:

**OpenAI** — Use `provider: openai` with any OpenAI model identifier (e.g. `gpt-4o`). Requires `OPENAI_API_KEY`.

**Self-hosted via OpenAI-compatible API** — Providers such as [vLLM](https://github.com/vllm-project/vllm) and [Ollama](https://ollama.com/) expose an OpenAI-compatible endpoint. The plan is to support these via a `base_url` field in the model block, enabling fully local or private inference with no external API dependency.

## Model Quality and Agent Level

The RPG-inspired leveling system (junior → mid → senior → principal) is designed to gate model quality by earned trust: junior agents use cost-efficient models; senior and principal agents unlock higher-capability models. This creates natural cost discipline — you do not pay for a powerful model until the agent has demonstrated it warrants one.

This gating is **informational-only in the current release**. You can assign any model to any agent regardless of level. Automatic level-based model selection is planned for Phase 2.

Suggested alignment between levels and models:

| Level | Suggested model |
|---|---|
| `junior` | `claude-haiku-4-5-20251001` |
| `mid` | `claude-sonnet-4-5-20251001` |
| `senior` | `claude-opus-4-5-20251001` |
| `principal` | `claude-opus-4-5-20251001` (or future frontier model) |

## Changing an Agent's Model

Edit the agent's YAML file and restart kaits:

```yaml
# agents/researcher.yaml
model:
  provider: anthropic
  model: claude-sonnet-4-5-20251001   # upgraded from haiku
```

No code change is required. The new model takes effect on the next conversation request after restart.

See [Change LLM Provider](../how-to/change-provider.md) for a step-by-step how-to.

## Cost Awareness

Each agent runs its full conversation history through the API on every message — there is no summarisation or truncation in the current release. Longer conversations accumulate more tokens per request. Choose cost-efficient models for agents that handle high-volume or exploratory conversations, and reserve expensive models for agents where output quality is critical.

!!! tip
    Monitor token usage in the [Anthropic console](https://console.anthropic.com) to understand per-agent costs. Assigning Haiku to junior agents and Opus only to senior/principal agents can reduce costs significantly on longer sessions.

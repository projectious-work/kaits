# Agent YAML Schema

Complete field reference for agent definition files in `agents/`. All files must be valid YAML. The loader uses PyYAML's safe loader — only standard YAML types are supported (strings, integers, lists, mappings).

!!! note
    YAML files in `agents/` are **seed data**. They populate the database the first time kaits starts with an empty database. Once agents exist in the database, the database is the source of truth. Use the character creator UI to create and modify agents; use YAML for version-controlled seed definitions.

## Full Schema

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `name` | string | Yes | — | Internal identifier. Unique across all agents. Lowercase, underscores allowed. Used as the dictionary key throughout the app. |
| `role` | string | Yes | — | Human-readable job title displayed in the dashboard (e.g. `Researcher`, `Project Manager`). |
| `goal` | string | Yes | — | One-sentence description of what this agent does. Displayed on the agent card. |
| `level` | string | No | `junior` | Experience level. Controls model quality, tools, autonomy, and context budget via gate enforcement. See valid values below. |
| `xp` | integer | No | `0` | Accumulated experience points. Drives automatic level promotion at defined thresholds. |
| `skills` | list of strings | No | `[]` | Named capabilities the agent possesses. Displayed on the agent card; used for skill gating. |
| `tools` | list of strings | No | `[]` | Named tools available to this agent. Gated by level. |
| `autonomy` | string | No | `supervised` | Autonomy boundary. Gated by level. See valid values below. |
| `system_prompt` | string | No | `""` | Instruction text sent as the system message on every API call. Use YAML block scalar (`\|`) for multiline content. |
| `model.provider` | string | No | `anthropic` | API provider. See valid values below. |
| `model.model` | string | No | `claude-haiku-4-5-20251001` | Model identifier as accepted by the provider API. |
| `model.base_url` | string | No | `""` | Base URL override for OpenAI-compatible endpoints (e.g. `http://localhost:11434/v1`). Ignored for `anthropic`. |
| `traits` | string | No | `""` | Free-text personality traits: tone, communication style, voice. LLM-interpreted at runtime. |
| `dispositions` | string | No | `""` | Free-text behavioral biases: cautiousness, boldness, creativity, risk tolerance. LLM-interpreted at runtime. |
| `guidelines` | string | No | `""` | Free-text behavioral rules and constraints that govern how this agent acts. LLM-interpreted at runtime. |
| `id` | string | No | auto | Database-assigned UUID. Do not set in YAML — generated on first save. |

## Valid Values

### `level`

| Value | XP threshold | Dashboard colour | Unlocks |
|---|---|---|---|
| `junior` | 0 | Green | Basic tools, `supervised` autonomy, cost-efficient models |
| `mid` | 100 | Blue | Additional tools, `guided` autonomy, mid-tier models |
| `senior` | 500 | Purple | Advanced tools, `autonomous` autonomy, high-capability models |
| `principal` | 2000 | Orange | All tools, any model, maximum context budget |

Agents are automatically promoted when their XP crosses a threshold.

### `autonomy`

| Value | Behaviour |
|---|---|
| `supervised` | Every action requires explicit human approval before execution. Default for new agents. |
| `guided` | Agent acts independently; flags decisions above a defined impact threshold for human review. |
| `autonomous` | Agent acts without approval. Suitable only for well-tested, low-risk agents. |

Autonomy is gated by level: `junior` agents are limited to `supervised`; `autonomous` is only available to `senior` and `principal` agents. The character creator enforces these gates.

### `model.provider`

| Value | Status | Implementation | API key required |
|---|---|---|---|
| `anthropic` | Supported | Official Anthropic SDK | `ANTHROPIC_API_KEY` |
| `openai` | Supported | httpx SSE (no `openai` package) | `OPENAI_API_KEY` |
| `openai-compatible` | Supported | httpx SSE, configurable `base_url` | Optional |

All three providers share the same streaming interface in `kaits/providers.py`. The `get_provider(name, base_url)` function returns the appropriate `Provider` instance.

## Personality Fields

Three free-text fields allow you to define an agent's personality in natural language. Unlike structured RPG stats, these fields are not constrained — write whatever describes the agent. The LLM interprets them at runtime.

### `traits`

Defines tone, voice, and communication style. Examples:

```yaml
traits: |
  Direct and concise. Prefers bullet points over prose. Avoids jargon unless
  the audience is clearly technical. Ends responses with a clear next step.
```

### `dispositions`

Defines behavioral biases: how the agent weighs risk, novelty, and caution. Examples:

```yaml
dispositions: |
  Cautious by default — flags uncertainty rather than guessing. Prefers
  reversible actions over irreversible ones. Willing to push back if a
  request seems premature.
```

### `guidelines`

Explicit rules and constraints that govern the agent's behavior. Examples:

```yaml
guidelines: |
  Never share raw API keys or credentials in responses. Always ask for
  clarification before making changes to production systems. Summarize
  what you plan to do before doing it.
```

## Minimal Valid Definition

The only required fields are `name`, `role`, and `goal`. The `model` block defaults to `anthropic` / `claude-haiku-4-5-20251001` if omitted.

```yaml
name: writer
role: Technical Writer
goal: Draft clear, concise documentation from technical inputs.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
```

## Full Example

```yaml
name: researcher
role: Researcher
level: junior
xp: 0
goal: Find, analyse, and synthesise information on any given topic.
skills:
  - web_research
  - analysis
  - synthesis
system_prompt: |
  You are the Researcher agent in the kaits platform. You specialise in
  finding information, analysing it critically, and producing clear,
  well-structured summaries. When given a research question, you break it
  down into sub-questions, gather evidence, and synthesise findings.
  Cite sources when possible.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
tools:
  - web_search
  - file_read
  - file_write
autonomy: supervised
traits: |
  Thorough and methodical. Prefers primary sources. Signals uncertainty
  with explicit confidence levels rather than hedging language.
dispositions: |
  Conservative in conclusions — only asserts what the evidence supports.
  Biased toward finding more sources rather than settling early.
guidelines: |
  Always cite sources. Flag when a question falls outside your knowledge
  cutoff. Never fabricate citations or data.
```

## Notes

- Agent filenames do not need to match the `name` field, but keeping them consistent (e.g. `researcher.yaml` → `name: researcher`) avoids confusion.
- Files are loaded in alphabetical filename order at startup for seeding an empty database.
- The `name` field is used as the conversation history key. Renaming an agent (changing `name`) will start a fresh conversation history for that agent.
- The `id` field is auto-assigned by the database. Never set it in YAML.

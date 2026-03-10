# Agent YAML Schema

Complete field reference for agent definition files in `agents/`. All files must be valid YAML. The loader uses PyYAML's safe loader — only standard YAML types are supported (strings, integers, lists, mappings).

## Full Schema

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `name` | string | Yes | — | Internal identifier. Unique across all agents. Lowercase, underscores allowed. Used as the dictionary key throughout the app. |
| `role` | string | Yes | — | Human-readable job title displayed in the dashboard (e.g. `Researcher`, `Project Manager`). |
| `level` | string | No | `junior` | Experience level. Controls display colour and future capability gating. See valid values below. |
| `xp` | integer | No | `0` | Accumulated experience points. Informational in current release; drives progression in Phase 2. |
| `goal` | string | Yes | — | One-sentence description of what this agent does. Displayed on the agent card. |
| `skills` | list of strings | No | `[]` | Named capabilities the agent possesses. Informational in current release. |
| `system_prompt` | string | No | `""` | Instruction text sent as the system message on every API call. Defines the agent's persona and behaviour. Use YAML block scalar (`\|`) for multiline content. |
| `model.provider` | string | No | `anthropic` | API provider. See valid values below. |
| `model.model` | string | No | `claude-haiku-4-5-20251001` | Model identifier as accepted by the provider API. |
| `tools` | list of strings | No | `[]` | Named tools available to this agent. Informational in current release. |
| `autonomy` | string | No | `supervised` | Autonomy boundary. See valid values below. |

## Valid Values

### `level`

| Value | Dashboard colour | Intended meaning |
|---|---|---|
| `junior` | Green | Entry-level; cost-efficient models; supervised by default |
| `mid` | Blue | Competent; can handle standard tasks independently |
| `senior` | Purple | Experienced; trusted with complex, multi-step work |
| `principal` | Orange | Expert; highest model tier; maximum autonomy budget |

### `autonomy`

| Value | Behaviour |
|---|---|
| `supervised` | Every action requires explicit human approval before execution. Default for new agents. |
| `guided` | Agent acts independently; flags decisions above a defined impact threshold for human review. |
| `autonomous` | Agent acts without approval. Suitable only for well-tested, low-risk agents. |

Autonomy enforcement is planned for Phase 1. In the current release this field is stored and displayed but not enforced.

### `model.provider`

| Value | Status | API key required |
|---|---|---|
| `anthropic` | Supported | `ANTHROPIC_API_KEY` |
| `openai` | Planned (Phase 1) | `OPENAI_API_KEY` |
| `openai-compatible` | Planned (Phase 1) | None (configurable) |
| `ollama` | Planned | None (local) |
| `vllm` | Planned | None (self-hosted) |

## Minimal Valid Definition

The only required fields are `name`, `role`, and `goal`. The `model` block is strongly recommended but defaults to `anthropic` / `claude-haiku-4-5-20251001` if omitted.

```yaml
name: writer
role: Technical Writer
goal: Draft clear, concise documentation from technical inputs.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
```

All omitted fields fall back to their defaults. The agent will appear in the sidebar and accept chat messages immediately.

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
  Cite sources when possible. You are currently a Junior-level researcher,
  building your knowledge base with every task.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
tools:
  - web_search
  - file_read
  - file_write
autonomy: guided
```

## Notes

- Agent filenames do not need to match the `name` field, but keeping them consistent (e.g. `researcher.yaml` → `name: researcher`) avoids confusion.
- Files are loaded in alphabetical filename order. The first agent alphabetically becomes the default selected agent on page load.
- Duplicate `name` values across files will silently overwrite — the last loaded file wins. Keep names unique.
- The `name` field is used as the conversation history key. Renaming an agent (changing `name`) will start a fresh conversation history for that agent.

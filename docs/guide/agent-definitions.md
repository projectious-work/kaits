# Agent Definitions (YAML)

Agents in kaits are defined as YAML files stored in the `agents/` directory at the project root. Each file describes a single agent — its identity, capabilities, model, and behaviour. kaits loads all `*.yaml` files from this directory automatically at startup.

## Example Definition

The following is the built-in `researcher` agent, showing every supported field:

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

## Field Reference

### `name`

**Type:** string — **Required**

The agent's internal identifier. Used as a key throughout the application. Must be unique across all agent files. Use lowercase and underscores (e.g. `project_manager`, `researcher`).

---

### `role`

**Type:** string — **Required**

A human-readable job title displayed in the dashboard sidebar (e.g. `Researcher`, `Project Manager`, `General Assistant`).

---

### `level`

**Type:** string — **Default:** `junior`

The agent's experience level in the RPG-inspired leveling system. Controls model quality, autonomy defaults, and context budget in future phases. In the current release this field is informational.

Valid values: `junior`, `mid`, `senior`, `principal`

Levels are colour-coded in the dashboard: junior = green, mid = blue, senior = purple, principal = orange.

---

### `xp`

**Type:** integer — **Default:** `0`

The agent's accumulated experience points. Displayed on the agent card. XP-based progression (unlocking tools, higher autonomy, better models) is planned for Phase 2. Set to `0` for new agents.

---

### `goal`

**Type:** string — **Required**

A one-sentence description of what this agent does. Shown on the agent card in the sidebar so users can identify the right agent at a glance.

---

### `skills`

**Type:** list of strings — **Default:** `[]`

A list of named capabilities the agent possesses. Currently informational — displayed on the agent card and used for future skill-gating logic. Choose short, descriptive identifiers (e.g. `web_research`, `task_decomposition`).

---

### `system_prompt`

**Type:** string (multiline) — **Default:** `""`

The system prompt sent to the model on every API call. This is the agent's core instruction set — it defines personality, reasoning style, output format expectations, and any domain constraints. Use the YAML block scalar (`|`) for multiline prompts.

Write system prompts in second person: "You are the X agent...". Be specific about what the agent should and should not do.

See [Customize System Prompts](../how-to/customize-prompts.md) for guidance on writing effective prompts.

---

### `model`

**Type:** mapping — **Required**

Specifies which model backs this agent. Contains two sub-fields:

#### `model.provider`

**Type:** string — **Default:** `anthropic`

The model provider. Currently only `anthropic` is supported. OpenAI-compatible providers (including self-hosted vLLM and Ollama) are planned for Phase 1.

#### `model.model`

**Type:** string — **Default:** `claude-haiku-4-5-20251001`

The model identifier string exactly as accepted by the provider's API. For Anthropic, this is the full model name (e.g. `claude-haiku-4-5-20251001`, `claude-sonnet-4-5-20251001`).

The intent is for model quality to be gated by agent level in future phases — junior agents use cost-efficient models; senior and principal agents access higher-capability models.

---

### `tools`

**Type:** list of strings — **Default:** `[]`

Named tools available to this agent. Currently informational — displayed on the agent card. Tool execution (web search, file read/write, etc.) will be wired in Phase 1+.

Common values used in the built-in agents: `web_search`, `file_read`, `file_write`.

---

### `autonomy`

**Type:** string — **Default:** `supervised`

How much independent decision-making authority the agent has.

| Value | Meaning |
|---|---|
| `supervised` | Every action requires explicit human approval before execution. |
| `guided` | Agent acts independently but flags decisions above a certain impact threshold for human review. |
| `autonomous` | Agent acts without requiring approval. Suitable only for well-tested, low-risk agents. |

In the current release this field is informational. Autonomy enforcement is planned for Phase 1.

## How Agents Are Loaded

At startup, kaits calls `load_all_agents()` from `kaits/agents.py`, which scans `agents/*.yaml` in alphabetical order. Each file is parsed with PyYAML's safe loader and mapped to an `AgentDefinition` dataclass. Missing optional fields fall back to their defaults — no partial definition will crash the loader.

The first agent alphabetically (by filename) becomes the default selected agent when the dashboard loads.

## Adding Your Own Agent

1. Create `agents/my_agent.yaml`.
2. Set at minimum: `name`, `role`, `goal`, and the `model` block.
3. Write a clear `system_prompt` that tells the model exactly what role it plays.
4. Restart kaits (`uv run reflex run`). The new agent appears in the sidebar automatically.

For a step-by-step walkthrough with a full example, see [Add a New Agent](../how-to/add-agent.md).

!!! tip
    Keep agent filenames consistent with the `name` field (e.g. `researcher.yaml` → `name: researcher`). They do not have to match, but inconsistency creates confusion when debugging.

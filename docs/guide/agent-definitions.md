# Agent Definitions

Agents in kaits are stored in the database. The **character creator UI** is the primary way to create and edit agents — it guides you through a four-step wizard (Identity → Personality → Configuration → Review) and saves directly to the database.

YAML files in the `agents/` directory are **seed data**: they populate the database the first time kaits starts with an empty database. After that, the database is the source of truth. Edits to YAML files will not override agents already in the database.

!!! tip
    Use the character creator for day-to-day agent management. Use YAML files for version-controlled seed definitions that bootstrap a fresh environment.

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
guidelines: |
  Always cite sources. Never fabricate citations or data.
```

## Field Reference

### `name`

**Type:** string — **Required**

The agent's internal identifier. Used as a key throughout the application. Must be unique across all agents. Use lowercase and underscores (e.g. `project_manager`, `researcher`).

---

### `role`

**Type:** string — **Required**

A human-readable job title displayed in the dashboard sidebar (e.g. `Researcher`, `Project Manager`, `General Assistant`).

---

### `level`

**Type:** string — **Default:** `junior`

The agent's experience level in the RPG-inspired leveling system. Gates model quality, autonomy, tools, and context budget.

Valid values: `junior`, `mid`, `senior`, `principal`

| Level | XP threshold | Colour |
|---|---|---|
| `junior` | 0 | Green |
| `mid` | 100 | Blue |
| `senior` | 500 | Purple |
| `principal` | 2000 | Orange |

Agents are automatically promoted when XP crosses a threshold.

---

### `xp`

**Type:** integer — **Default:** `0`

The agent's accumulated experience points. Drives automatic level promotion. Displayed as a progress bar in the dashboard. Set to `0` for new agents.

---

### `goal`

**Type:** string — **Required**

A one-sentence description of what this agent does. Shown on the agent card in the sidebar so users can identify the right agent at a glance.

---

### `skills`

**Type:** list of strings — **Default:** `[]`

A list of named capabilities the agent possesses. Displayed on the agent card. Choose short, descriptive identifiers (e.g. `web_research`, `task_decomposition`).

---

### `system_prompt`

**Type:** string (multiline) — **Default:** `""`

The system prompt sent to the model on every API call. This is the agent's core instruction set — it defines role, reasoning style, output format expectations, and domain constraints. Use the YAML block scalar (`|`) for multiline prompts.

Write system prompts in second person: "You are the X agent...". Be specific about what the agent should and should not do.

See [Customize System Prompts](../how-to/customize-prompts.md) for guidance on writing effective prompts.

---

### `model`

**Type:** mapping — **Required**

Specifies which model backs this agent. Contains three sub-fields:

#### `model.provider`

**Type:** string — **Default:** `anthropic`

The model provider. All three values are fully supported:

| Value | Backend |
|---|---|
| `anthropic` | Anthropic Messages API (official SDK) |
| `openai` | OpenAI Chat Completions API (httpx) |
| `openai-compatible` | Any OpenAI-compatible endpoint (vLLM, Ollama) |

#### `model.model`

**Type:** string — **Default:** `claude-haiku-4-5-20251001`

The model identifier string exactly as accepted by the provider's API.

Model quality is gated by agent level: the character creator enforces that junior agents use cost-efficient models, while senior and principal agents access higher-capability models.

#### `model.base_url`

**Type:** string — **Default:** `""` (uses provider default)

Base URL override for OpenAI-compatible endpoints. Required when `provider` is `openai-compatible`. Ignored for `anthropic`. Leave empty for the official OpenAI API.

```yaml
# Ollama running locally
model:
  provider: openai-compatible
  model: llama3.2
  base_url: http://localhost:11434/v1
```

---

### `tools`

**Type:** list of strings — **Default:** `[]`

Named tools available to this agent. Gated by agent level — higher-level agents unlock more tools.

Common values used in the built-in agents: `web_search`, `file_read`, `file_write`.

---

### `autonomy`

**Type:** string — **Default:** `supervised`

How much independent decision-making authority the agent has. Gated by level.

| Value | Meaning | Minimum level |
|---|---|---|
| `supervised` | Every action requires explicit human approval. | `junior` |
| `guided` | Agent acts independently; flags high-impact decisions for review. | `mid` |
| `autonomous` | Agent acts without requiring approval. | `senior` |

---

### Personality Fields

Three free-text fields define the agent's personality in natural language. Unlike structured RPG stats, these fields have no constraints — write whatever describes the agent. The LLM interprets them at runtime, making the personality functionally meaningful (a "cautious" agent actually behaves cautiously).

#### `traits`

**Type:** string — **Default:** `""`

Tone, voice, and communication style.

```yaml
traits: |
  Direct and concise. Prefers bullet points over prose. Ends responses
  with a clear next step or question.
```

#### `dispositions`

**Type:** string — **Default:** `""`

Behavioral biases: how the agent weighs risk, novelty, and caution.

```yaml
dispositions: |
  Cautious by default — flags uncertainty rather than guessing. Prefers
  reversible actions over irreversible ones.
```

#### `guidelines`

**Type:** string — **Default:** `""`

Explicit rules and constraints that govern the agent's behavior.

```yaml
guidelines: |
  Never share raw API keys in responses. Always summarize what you plan
  to do before doing it. Ask for clarification before making irreversible changes.
```

---

## How Agents Are Loaded

At startup, kaits seeds the database from YAML files in `agents/` only when the database is empty (`seed_agents_from_yaml()` in `kaits/db.py`). After seeding, the database (`kaits.db` by default) is the source of truth.

The character creator UI creates agents directly in the database via the API. YAML changes do not affect a running instance with an existing database.

## Adding Your Own Agent

The recommended way is to use the character creator UI:

1. Click **Create Agent** in the dashboard.
2. Complete the four-step wizard: Identity → Personality → Configuration → Review.
3. The agent appears in the sidebar immediately — no restart needed.

To add an agent via YAML (for a fresh environment or seed data):

1. Create `agents/my_agent.yaml`.
2. Set at minimum: `name`, `role`, `goal`, and the `model` block.
3. Write a clear `system_prompt` and any personality fields.
4. Start kaits with an empty database. The agent is seeded automatically.

For a step-by-step walkthrough, see [Add a New Agent](../how-to/add-agent.md).

!!! tip
    Keep agent filenames consistent with the `name` field (e.g. `researcher.yaml` → `name: researcher`). They do not have to match, but inconsistency creates confusion when debugging.

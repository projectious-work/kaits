# Character Creator

The character creator is a four-step wizard for creating new agents. It guides you through naming and describing the agent, defining its personality, configuring its technical settings, and reviewing everything before saving.

Open it by clicking **+ New Agent** in the sidebar.

## Step 1 — Identity

Set the agent's name, role, and goal.

| Field | Description |
|---|---|
| **Name** | Display name shown in the sidebar and chat header. Must be 1–50 characters, letters, numbers, spaces, hyphens, and underscores only. |
| **Role** | The agent's job title or function — e.g. "Researcher", "Developer", "PM". Shown on the agent card. |
| **Goal** | One or two sentences describing what the agent exists to accomplish. Becomes part of the system prompt. |

## Step 2 — Personality

Define how the agent thinks and communicates using three free-text fields.

| Field | Guidance |
|---|---|
| **Traits** | Adjectives describing disposition and character. Example: `methodical, direct, pragmatic, curious`. |
| **Dispositions** | Behavioural tendencies or stances. Example: `prefers concise output, asks clarifying questions before acting`. |
| **Guidelines** | Rules the agent should follow. Example: `always cite sources, never speculate without flagging uncertainty`. |

!!! info "How personality fields are used"
    These fields are free-text. There is no fixed vocabulary. The LLM interprets them at runtime — the more specific and concrete your descriptions, the more consistently the agent will embody them.

All three fields are optional. An agent with no personality entries uses its role and goal as the sole behavioural guide.

## Step 3 — Configuration

Set the technical parameters that control the agent's capabilities.

| Field | Description |
|---|---|
| **Level** | Starting level: Junior, Mid, Senior, or Principal. Level gates tools, autonomy, and model choices. |
| **Autonomy** | How independently the agent acts: Supervised, Guided, or Autonomous. Must be within the selected level's gate. |
| **Model provider** | Anthropic or OpenAI (requires the corresponding API key). |
| **Model name** | Specific model — e.g. `claude-haiku-4-5-20251001`. Options shown depend on the provider. |

!!! warning "Gate enforcement"
    Options that exceed the selected level's gates are flagged with a warning. For example, selecting **Autonomous** autonomy for a **Junior** agent will trigger a gate violation notice — Junior agents are restricted to Supervised only. Resolve violations before saving.

See [Progression](../concepts/progression.md) for a full table of what each level permits.

## Step 4 — Review

The final step shows a summary of all fields before the agent is saved to the database.

Review confirms:

- Identity: name, role, goal
- Personality: traits, dispositions, guidelines
- Configuration: level, autonomy, model provider, model name, XP (starts at 0)
- Any gate violation warnings

Click **Create Agent** to save. The agent is written to the database and immediately available in the sidebar. Click **Back** to return to any earlier step.

!!! note "YAML files are seed data only"
    Agents created via the character creator are stored in the database, not in YAML files. The YAML files in `agents/` are seed data used only to populate an empty database on first run. The database is the source of truth.

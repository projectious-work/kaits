# Add a New Agent

Agents are defined as YAML files in the `agents/` directory. Adding a new agent requires no code changes — create a file, fill in the fields, and restart the server.

## Steps

### 1. Create a YAML file in `agents/`

Name the file after the agent (lowercase, no spaces):

```
agents/
├── assistant.yaml
├── pm.yaml
├── researcher.yaml
└── analyst.yaml   ← your new agent
```

### 2. Define the agent

At minimum, provide `name`, `role`, `goal`, and the `model` block. Add a `system_prompt` to give the agent a distinct personality and behavioural contract.

```yaml
name: analyst
role: Data Analyst
level: junior
xp: 0
goal: Analyse data, identify patterns, and produce clear findings.
skills:
  - data_analysis
  - statistics
  - visualization
system_prompt: |
  You are the Data Analyst agent in the kaits platform. You specialise in
  analysing structured and unstructured data, identifying trends, and
  explaining findings clearly. When given a dataset or a research question,
  you break it into analytical sub-questions, apply appropriate methods, and
  summarise results with supporting evidence. You are currently a Junior-level
  analyst, building your analytical repertoire with every task.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
tools:
  - file_read
  - web_search
autonomy: supervised
```

### 3. Restart the server

Agents are loaded once at startup. Stop `reflex run` (Ctrl-C) and restart:

```bash
uv run reflex run
```

### 4. Verify in the dashboard

Open `http://localhost:3000`. Your new agent card appears in the sidebar with its name, role, level, XP, goal, and skills. Click the card to open a conversation.

## Field Reference

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Unique identifier (lowercase, no spaces). Used as the dict key internally. |
| `role` | Yes | Human-readable role label displayed on the agent card. |
| `level` | No | `junior`, `mid`, `senior`, or `principal`. Defaults to `junior`. |
| `xp` | No | Starting XP. Defaults to `0`. |
| `goal` | Yes | One-sentence description of what the agent does. Displayed on the card. |
| `skills` | No | List of skill names. Displayed on the card; not enforced in Phase 0. |
| `system_prompt` | Recommended | The agent's personality and behavioural contract. Sent as the `system` parameter on every API call. |
| `model.provider` | No | LLM provider. Currently only `anthropic` is supported. Defaults to `anthropic`. |
| `model.model` | No | Model name for the provider. Defaults to `claude-haiku-4-5-20251001`. |
| `tools` | No | Tool names available to the agent. Informational in Phase 0. |
| `autonomy` | No | `supervised`, `guided`, or `autonomous`. Informational in Phase 0. Defaults to `supervised`. |

## Tips

- Keep the `system_prompt` under ~500 words. Shorter prompts are clearer and cheaper per call.
- The `name` field is the conversation history key — changing it after the agent has been used will start a fresh conversation history.
- The sidebar lists agents in alphabetical filename order. If you want your agent to appear first, name the file accordingly (e.g. `_my_agent.yaml` or `a_my_agent.yaml`).
- See [Customize System Prompts](customize-prompts.md) for guidance on writing effective system prompts.
- See [Agent YAML Schema](../reference/agent-schema.md) for the complete field reference with all valid values.

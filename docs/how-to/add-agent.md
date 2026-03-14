# Add a New Agent

There are two ways to create agents in kaits: the **character creator UI** (recommended) and **YAML seed files** (for version-controlled defaults).

## Option 1: Character Creator (Recommended)

The dashboard includes a guided wizard for creating agents — no code or config files needed.

### Steps

1. **Open the dashboard** at `http://localhost:3000`
2. **Click "New Agent"** in the sidebar footer
3. **Walk through the 4-step wizard:**

| Step | What you fill in |
|---|---|
| **Identity** | Name, role, goal (all required) |
| **Personality** | Traits, dispositions, guidelines (free-text, LLM-interpreted) |
| **Configuration** | Model provider/name, base URL, autonomy, skills, tools, system prompt |
| **Review** | Verify all fields, check gate warnings, then create |

4. **The agent appears immediately** in the sidebar — no restart needed

!!! info "Gate Enforcement"
    New agents start at **junior** level. The review step shows warnings if your configuration exceeds junior-level gates (e.g. selecting autonomous mode or Opus-class models). The agent is still created, but gate violations are flagged.

### Personality Fields (DEC-019)

The personality step defines how the LLM *behaves* at runtime:

- **Traits** — Tone, communication style, persona voice (e.g. "calm, analytical, uses metaphors from nature")
- **Dispositions** — Tendencies in decision-making (e.g. "cautious about external dependencies, favours simplicity")
- **Guidelines** — Behavioural rules and constraints (e.g. "always cite sources, never make up data")

These fields are sent alongside the system prompt to shape the agent's personality.

## Option 2: YAML Seed Files

YAML files in `agents/` are loaded into the database on first startup (when the agents table is empty). This is useful for version-controlled defaults or team-wide agent definitions.

```yaml
name: analyst
role: Data Analyst
level: junior
xp: 0
goal: Analyse data, identify patterns, and produce clear findings.
traits: "methodical, precise, explains findings with supporting evidence"
dispositions: "prefers quantitative over qualitative, cautious about causal claims"
guidelines: "always show your working, cite data sources, flag limitations"
skills:
  - data_analysis
  - statistics
system_prompt: |
  You are the Data Analyst agent in the kaits platform.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
tools:
  - file_read
autonomy: supervised
```

After adding a YAML file, restart the server. The agent is seeded into the database. Subsequent changes should be made via the character creator or directly in the database — YAML files are **seed data only**.

!!! warning "YAML is not the source of truth"
    The database is the authoritative store for agents. YAML files are only read when the agents table is empty. Editing a YAML file after initial seeding has no effect.

## Field Reference

See [Agent YAML Schema](../reference/agent-schema.md) for the complete field reference.

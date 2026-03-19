# Agents

An agent in kaits is an autonomous unit of work — think of it as a team member you hire, equip, and assign tasks to. Each agent has an identity, a model powering it, a personality that shapes how it communicates, a set of tools and skills it can use, and a level that reflects how much it has earned your trust.

## What Makes an Agent

Every agent is defined by seven things:

| Property | What it is | Example |
|---|---|---|
| **Identity** | Name, role, and goal | `name: researcher`, `role: Researcher`, `goal: Gather accurate information` |
| **Model backend** | Which AI model powers it | `model.provider: anthropic`, `model.model: claude-haiku-4-5-20251001` |
| **Personality** | Free-text traits, dispositions, and guidelines | `traits: Direct and concise. Prefers bullet points.` |
| **Tools** | External actions the agent can take | web search, file read/write, code execution |
| **Skills** | Domain capabilities the agent has developed | `web_research`, `summarization`, `task_decomposition` |
| **Level** | Progression rank that gates capabilities | Junior, Mid, Senior, or Principal |
| **Department** | Organizational unit and reporting line | `department: engineering`, `reports_to: pm` |

## Personality: Free-Text Behavioral Definition

Unlike structured RPG stats, personality is defined in natural language. Three fields let you describe the agent's character freely — the LLM interprets them at runtime, making the personality functionally meaningful:

- **`traits`** — tone, voice, and communication style ("Direct and concise. Prefers bullet points.")
- **`dispositions`** — behavioral biases ("Cautious by default. Flags uncertainty rather than guessing.")
- **`guidelines`** — explicit rules and constraints ("Never share API keys. Always cite sources.")

This hybrid design combines structured attributes (gated by progression) with unconstrained creative expression — a cautious agent actually behaves cautiously, not just because of a numeric stat, but because the LLM understands the intent.

## Defining an Agent

The primary way to create an agent is the **character creator UI** — a four-step wizard (Identity → Personality → Configuration → Review) that saves to the database. Agents can also be defined in YAML for version-controlled seed data:

```yaml
name: researcher
role: Researcher
goal: Find accurate, relevant information to support other agents and users.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
level: junior
autonomy: supervised
tools:
  - web_search
  - file_read
system_prompt: |
  You are a careful, thorough researcher. Always cite your sources.
  Prefer primary sources over summaries. Flag uncertainty explicitly.
traits: |
  Methodical and precise. Signals uncertainty with explicit confidence
  levels rather than hedging language.
dispositions: |
  Conservative in conclusions — only asserts what the evidence supports.
  Biased toward finding more sources rather than settling early.
guidelines: |
  Always cite sources. Never fabricate citations or statistics.
```

!!! note
    YAML files in `agents/` are seed data — they populate an empty database at startup. Once agents are in the database, the database is the source of truth. Use the character creator UI for live changes.

See [Agent Definitions](../guide/agent-definitions.md) for the full field reference, and [Agent YAML Schema](../reference/agent-schema.md) for the complete schema.

## Built-In Agents

kaits ships with three built-in agents that cover the core workflow loop:

| Agent | Role | Primary purpose |
|---|---|---|
| **Assistant** | General assistant | Answers questions, drafts content, handles everyday requests |
| **Researcher** | Information gatherer | Searches the web, summarises sources, builds knowledge |
| **PM** | Project manager | Structures tasks, maintains the backlog, coordinates handoffs |

These agents are conversational by default — chat is the primary way to interact with them. The PM agent also handles task intake: give it a free-text description of what you want done, and it structures it into a tracked task.

## Agents Grow Over Time

Agents are not static. They earn XP through task completion, quality ratings, and efficient execution. As they level up, they unlock better models, larger context budgets, more tool slots, and greater autonomy. Promotion is automatic when XP crosses the level threshold.

| Level | XP threshold | Unlocks |
|---|---|---|
| Junior | 0 | Basic tools, supervised autonomy, cost-efficient models |
| Mid | 100 | Additional tools, guided autonomy, mid-tier models |
| Senior | 500 | Advanced tools, autonomous mode, high-capability models |
| Principal | 2000 | All tools, any model, maximum context budget |

See [Skills & Leveling](skills-and-leveling.md) for the full progression model.

## Departments and Org Charts

Agents belong to departments (e.g., `engineering`, `qa`, `product`, `research`). This membership drives two things:

1. **Floor plan placement** — the virtual office floor plan on the dashboard places agents in the correct room based on their department.
2. **Department routing** — when a process template step specifies a `target_role` like `"qa"`, the routing system resolves it to the right agent automatically.

The `reports_to` field records the agent's direct manager (by name). This is used for escalation chains — if an agent cannot resolve a task, it escalates to its `reports_to` agent.

## Automation vs. Subscription Agents (DEC-026)

Agents have an `agent_class` field that determines how they run:

- **`automation`** (default) — heartbeat-driven, use pay-per-token API providers, run 24/7 in the background. These are the workhorses of the system.
- **`subscription`** — human-initiated, use subscription-tier providers (Claude Max, etc.). They only run when the human explicitly starts them. Tasks targeting subscription agents always require a human review step before execution — this is a legal compliance requirement, not optional.

## Key Design Decisions

- **Database-first:** The database is the source of truth for agent definitions. YAML files are seed data for bootstrapping. The character creator UI is the primary creation path.
- **Multi-provider:** The `model.provider` field accepts `anthropic`, `openai`, or `openai-compatible` — Claude, OpenAI models, or self-hosted endpoints like Ollama and vLLM all work today (see [Model Configuration](../guide/model-configuration.md)).
- **Swappable backends:** The model powering an agent can be changed without redefining the agent's identity, personality, skills, or task history.
- **Personality at any level:** Free-text personality fields (`traits`, `dispositions`, `guidelines`) are unconstrained by the progression system — a junior agent can have a richly defined personality from day one.

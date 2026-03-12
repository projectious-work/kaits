# Agents

An agent in kaits is an autonomous unit of work — think of it as a team member you hire, equip, and assign tasks to. Each agent has an identity, a model powering it, a set of tools and skills it can use, and a level that reflects how much it has earned your trust.

## What Makes an Agent

Every agent is defined by five things:

| Property | What it is | Example |
|---|---|---|
| **Identity** | Name, role, and goal | `name: researcher`, `role: Researcher`, `goal: Gather accurate information` |
| **Model backend** | Which AI model powers it | `model.provider: anthropic`, `model.model: claude-haiku-4-5-20251001` |
| **Tools** | External actions the agent can take | web search, file read/write, code execution |
| **Skills** | Domain capabilities the agent has developed | `web_research`, `summarization`, `task_decomposition` |
| **Level** | Progression rank that gates capabilities | Junior, Mid, Senior, or Principal |

The agent's personality and approach to work are shaped by its system prompt — a concise instruction set that tells it who it is and how it should behave.

## Defining an Agent

Agents are defined in YAML. Here is a minimal example:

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
```

The same definition can be edited visually in the kaits dashboard — both the YAML file and the UI builder produce the same underlying schema (see [Agent Schema](../reference/agent-schema.md)).

## The Three MVP Agents

kaits ships with three built-in agents that cover the core workflow loop:

| Agent | Role | Primary purpose |
|---|---|---|
| **Assistant** | General assistant | Answers questions, drafts content, handles everyday requests |
| **Researcher** | Information gatherer | Searches the web, summarises sources, builds knowledge |
| **PM** | Project manager | Structures tasks, maintains the backlog, coordinates handoffs |

These agents are conversational by default — chat is the primary way to interact with them. The PM agent also handles task intake: give it a free-text description of what you want done, and it structures it into a tracked task.

## Agents Grow Over Time

Agents are not static. They earn XP through task completion, quality ratings, and efficient execution. As they level up, they unlock better models, larger context budgets, more tool slots, and greater autonomy. A fresh Junior agent runs on a fast, cheap model and operates under close supervision. A Principal agent runs on the best available model and executes independently.

See [Skills & Leveling](skills-and-leveling.md) for the full progression model.

## Key Design Decisions

- **YAML-first:** Agent definitions are version-controllable files, not opaque database records.
- **Model-agnostic:** The `model.provider` and `model.model` fields accept any supported backend — Claude, OpenAI, or self-hosted (see [Model Configuration](../guide/model-configuration.md)).
- **Swappable backends:** The model powering an agent can be changed without redefining the agent's identity, skills, or task history.

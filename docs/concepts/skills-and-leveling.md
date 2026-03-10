# Skills & Leveling

kaits borrows from RPG character progression to make agent management intuitive. Agents earn experience, develop skills, and level up — and their capabilities grow with them. This is not just a metaphor: the level system enforces real cost discipline and earned trust.

## Skills

A skill is a named capability that an agent has demonstrated or been given. Skills fall into three categories:

| Type | How acquired | Example |
|---|---|---|
| **Innate** | Comes with the agent's role | PM agents have `task_decomposition`; Researchers have `web_research` |
| **Acquired** | Unlocked by completing relevant tasks | Finishing many summarisation tasks unlocks `summarization` |
| **Trained** | Explicitly added by the user | You add `sql_query` to an agent that will work with your database |

Skills affect which tasks an agent is assigned and how well it handles them. Over time, an agent's skill profile becomes a useful signal of what it is actually good at — not just what its role says.

## Levels

Agents progress through four levels:

| Level | Label | What it reflects |
|---|---|---|
| 1 | **Junior** | New, untested, operating under close supervision |
| 2 | **Mid** | Reliable on routine tasks, some autonomy |
| 3 | **Senior** | Trusted for complex tasks, light oversight |
| 4 | **Principal** | Fully trusted, executes independently |

### What Levels Gate

Level is not cosmetic. It directly controls the resources and permissions an agent has:

| Capability | Junior | Mid | Senior | Principal |
|---|---|---|---|---|
| Model quality | Haiku-class | Haiku / Sonnet | Sonnet | Opus-class |
| Context budget | Small | Medium | Large | Maximum |
| Tool slots | 2 | 4 | 6 | Unlimited |
| Autonomy default | Supervised | Guided | Guided | Autonomous |
| Retry budget | 1 | 2 | 3 | 5 |

!!! info "MVP note"
    In the current MVP, level gating is informational — the dashboard shows the values, but model selection is still manual. Functional gating (automatic model assignment by level) ships in Phase 2.

## XP Sources

Agents earn experience points (XP) from:

- **Tasks completed** — base XP per task, scaled by complexity
- **Quality ratings** — human thumbs up/down on task outputs
- **Efficiency** — completing tasks within token and time budgets
- **Knowledge contributed** — producing reusable outputs (summaries, templates, research) that other agents use
- **Successful handoffs** — a handoff that the receiving agent accepts without revision counts as a quality signal

## The RPG Equipment Analogy

If you think of your agents as RPG characters, here is how the gear maps:

| RPG concept | kaits equivalent |
|---|---|
| Weapon (damage output) | Model quality |
| Armor (damage resistance) | Error tolerance / retry budget |
| Carry capacity | Context budget (how much it can hold in mind) |
| Magic scrolls | Prompt templates |
| Equipment slots | Tool slots |
| Party role | Autonomy default (tank = supervised, scout = autonomous) |

The analogy is intentional: outfitting an agent for a task should feel like preparing a character for a dungeon run. The right loadout matters.

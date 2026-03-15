# Progression

Agents earn experience points (XP) through interactions and advance through four levels. Leveling is not cosmetic — each level unlocks access to more capable models, more tools, higher autonomy, and a larger context window.

## Levels and XP Thresholds

| Level | Label | XP to reach |
|---|---|---|
| 1 | **Junior** | 0 (starting level) |
| 2 | **Mid** | 100 XP |
| 3 | **Senior** | 500 XP |
| 4 | **Principal** | 2000 XP |

An agent always begins as Junior. There is no way to skip levels through configuration — XP must be earned.

## XP Sources

| Action | XP awarded |
|---|---|
| Message completed (successful exchange) | 5 |
| Task completed | 25 |
| Quality bonus (positive user rating) | 10 |

XP accumulates across sessions. The database persists each agent's current XP and level.

## Auto-Promotion

Promotion is automatic. After every XP award, the engine checks whether the agent's cumulative XP meets the threshold for the next level. If it does, the agent is promoted immediately — no manual action required.

Multi-level jumps are handled: if an agent jumps from 0 to 600 XP in one session, it is promoted to Senior directly (skipping Mid). A promotion toast is shown in the UI when this occurs.

## Stat Gating

Each level gates four capabilities. Agents cannot be configured beyond their level's limits.

| Capability | Junior | Mid | Senior | Principal |
|---|---|---|---|---|
| Max tools | 3 | 5 | 8 | Unlimited |
| Allowed autonomy | Supervised | Supervised, Guided | Supervised, Guided, Autonomous | Supervised, Guided, Autonomous |
| Allowed models | Haiku-class | Haiku, Sonnet, GPT-4o-mini | Haiku, Sonnet, Opus, GPT-4o-mini, GPT-4o | All models |
| Max context tokens | 4,096 | 8,192 | 16,384 | 200,000 |

Gate violations are checked when saving an agent in the character creator and displayed as warnings. An agent already in the database that later falls out of compliance (e.g. a downgrade scenario) will have violations reported by `check_gate_violations()` but remains functional.

!!! info "Model prefixes"
    Model gating is based on name prefixes. Any model whose name starts with an allowed prefix is permitted at that level. Principal agents have no model restrictions — the allowed list is empty, meaning all models pass.

## Progress Bar

Each agent card in the sidebar displays an XP progress bar showing progress toward the next level. At Principal (max level), the bar shows as full. The percentage is computed as:

```
progress = (current_xp - current_level_threshold) / (next_level_threshold - current_level_threshold)
```

This is surfaced via `progression_summary()` in `kaits/progression.py`, which returns the current XP, next threshold, and progress percentage for UI display.

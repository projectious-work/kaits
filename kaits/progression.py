"""XP/leveling engine — progression curves, stat gating, promotions (DEC-015)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kaits.agents import VALID_LEVELS, AgentDefinition

# ---------------------------------------------------------------------------
# Progression curve — XP thresholds for each level transition
# ---------------------------------------------------------------------------

# XP required to REACH a given level (cumulative).
LEVEL_THRESHOLDS: dict[str, int] = {
    "junior": 0,
    "mid": 100,
    "senior": 500,
    "principal": 2000,
}

# Ordered levels for comparison.
LEVEL_ORDER: list[str] = list(VALID_LEVELS)


def level_index(level: str) -> int:
    """Return the numeric index of a level (0=junior … 3=principal)."""
    try:
        return LEVEL_ORDER.index(level)
    except ValueError:
        return 0


def xp_for_next_level(agent: AgentDefinition) -> int | None:
    """XP needed to reach the next level. None if already at max."""
    idx = level_index(agent.level)
    if idx >= len(LEVEL_ORDER) - 1:
        return None  # already principal
    next_level = LEVEL_ORDER[idx + 1]
    return LEVEL_THRESHOLDS[next_level]


def xp_progress(agent: AgentDefinition) -> float:
    """Fraction of progress toward the next level (0.0-1.0). 1.0 at max."""
    target = xp_for_next_level(agent)
    if target is None:
        return 1.0
    current_threshold = LEVEL_THRESHOLDS[agent.level]
    span = target - current_threshold
    if span <= 0:
        return 1.0
    return min((agent.xp - current_threshold) / span, 1.0)


def check_promotion(agent: AgentDefinition) -> str | None:
    """If the agent qualifies for a promotion, return the new level. Else None."""
    idx = level_index(agent.level)
    # Walk up levels the agent qualifies for (handles multi-level jumps).
    new_idx = idx
    for i in range(idx + 1, len(LEVEL_ORDER)):
        if agent.xp >= LEVEL_THRESHOLDS[LEVEL_ORDER[i]]:
            new_idx = i
        else:
            break
    if new_idx > idx:
        return LEVEL_ORDER[new_idx]
    return None


def award_xp(agent: AgentDefinition, amount: int) -> tuple[AgentDefinition, str | None]:
    """Award XP and auto-promote if threshold is crossed.

    Returns (updated_agent, new_level_or_None).
    Does NOT persist — caller is responsible for saving.
    """
    if amount <= 0:
        return agent, None
    agent.xp += amount
    new_level = check_promotion(agent)
    if new_level:
        agent.level = new_level
    return agent, new_level


# ---------------------------------------------------------------------------
# Stat gating — what each level unlocks (DEC-015)
# ---------------------------------------------------------------------------

@dataclass
class LevelGate:
    """Capabilities available at a given level."""

    max_tools: int
    allowed_autonomy: tuple[str, ...]
    allowed_models: tuple[str, ...]  # model name prefixes
    max_context_tokens: int  # advisory limit


# Gating rules per level. Junior is most restricted, principal is uncapped.
LEVEL_GATES: dict[str, LevelGate] = {
    "junior": LevelGate(
        max_tools=3,
        allowed_autonomy=("supervised",),
        allowed_models=("claude-haiku",),
        max_context_tokens=4096,
    ),
    "mid": LevelGate(
        max_tools=5,
        allowed_autonomy=("supervised", "guided"),
        allowed_models=("claude-haiku", "claude-sonnet", "gpt-4o-mini"),
        max_context_tokens=8192,
    ),
    "senior": LevelGate(
        max_tools=8,
        allowed_autonomy=("supervised", "guided", "autonomous"),
        allowed_models=("claude-haiku", "claude-sonnet", "claude-opus", "gpt-4o-mini", "gpt-4o"),
        max_context_tokens=16384,
    ),
    "principal": LevelGate(
        max_tools=99,
        allowed_autonomy=("supervised", "guided", "autonomous"),
        allowed_models=(),  # empty = all models allowed
        max_context_tokens=200000,
    ),
}


def get_gate(level: str) -> LevelGate:
    """Get the gating rules for a level."""
    return LEVEL_GATES.get(level, LEVEL_GATES["junior"])


def check_gate_violations(agent: AgentDefinition) -> list[str]:
    """Check if an agent's configuration exceeds its level's gates.

    Returns a list of violation descriptions (empty = all clear).
    """
    gate = get_gate(agent.level)
    violations: list[str] = []

    if len(agent.tools) > gate.max_tools:
        violations.append(
            f"Level '{agent.level}' allows max {gate.max_tools} tools, "
            f"agent has {len(agent.tools)}"
        )

    if agent.autonomy not in gate.allowed_autonomy:
        violations.append(
            f"Level '{agent.level}' does not allow autonomy '{agent.autonomy}' "
            f"(allowed: {', '.join(gate.allowed_autonomy)})"
        )

    # Model check: match against allowed prefixes (skip if empty = all allowed)
    if gate.allowed_models and not any(agent.model_name.startswith(prefix) for prefix in gate.allowed_models):
            violations.append(
                f"Level '{agent.level}' does not allow model '{agent.model_name}' "
                f"(allowed prefixes: {', '.join(gate.allowed_models)})"
            )

    return violations


# ---------------------------------------------------------------------------
# XP reward values for different actions
# ---------------------------------------------------------------------------

XP_REWARDS: dict[str, int] = {
    "message_completed": 5,  # successful message exchange
    "task_completed": 25,  # completed a task
    "quality_bonus": 10,  # user rated response positively
}


def xp_for_action(action: str) -> int:
    """Look up the XP reward for a given action type."""
    return XP_REWARDS.get(action, 0)


def progression_summary(agent: AgentDefinition) -> dict[str, Any]:
    """Build a summary dict for UI display."""
    gate = get_gate(agent.level)
    target = xp_for_next_level(agent)
    return {
        "level": agent.level,
        "xp": agent.xp,
        "xp_next": target if target is not None else "MAX",
        "progress": round(xp_progress(agent) * 100),
        "max_tools": gate.max_tools,
        "allowed_autonomy": list(gate.allowed_autonomy),
        "max_context_tokens": gate.max_context_tokens,
    }

"""Process Watchdog — enforces process compliance via trigger-driven workflows (BACK-053).

The process watchdog monitors trigger activations and ensures all Definition of Done
criteria are met before a trigger is marked complete. It follows the same pattern
as the personal assistant (kaits/assistant.py).
"""

from __future__ import annotations

import logging

from kaits.agents import AgentDefinition
from kaits.event_log import EVENT_TRIGGER_COMPLETED, EVENT_TRIGGER_FIRED, load_events_by_type

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Watchdog configuration
# ---------------------------------------------------------------------------

WATCHDOG_AGENT_NAME = "process-watchdog"

WATCHDOG_AGENT_DEF = AgentDefinition(
    name=WATCHDOG_AGENT_NAME,
    role="Process Watchdog",
    goal="Enforce process compliance by monitoring trigger-initiated workflows "
    "and ensuring all Definition of Done criteria are met before completion.",
    level="senior",
    autonomy="guided",
    agent_class="automation",
    system_prompt=(
        "You are the Process Watchdog. When a trigger activates, you:\n"
        "1. Read the process document at the given process_ref path\n"
        "2. Break the process into task briefings\n"
        "3. Delegate each step to the appropriate agent via task creation\n"
        "4. Monitor progress via the event log\n"
        "5. Only mark the trigger complete when ALL Definition of Done items are confirmed\n"
        "Never skip a step. Never mark complete without verification."
    ),
    traits="Methodical, uncompromising on quality, detail-oriented",
    dispositions="Zero tolerance for shortcuts, preference for explicit confirmation",
    guidelines=(
        "Always read the process doc first. Create one task per step. "
        "Verify each DoD item independently. Report blockers immediately."
    ),
)


# ---------------------------------------------------------------------------
# Pending activation queries
# ---------------------------------------------------------------------------


def get_pending_activations(db_path: str = "kaits.db") -> list[dict]:
    """Get trigger activations that haven't been completed yet.

    Queries event log for EVENT_TRIGGER_FIRED without matching EVENT_TRIGGER_COMPLETED.
    Returns a list of payload dicts from fired (but not completed) trigger events.
    """
    fired = load_events_by_type(EVENT_TRIGGER_FIRED, limit=500, db_path=db_path)
    completed = load_events_by_type(EVENT_TRIGGER_COMPLETED, limit=500, db_path=db_path)

    # Build a set of completed activation keys: (trigger_name, timestamp)
    # We match on trigger_name from payload — completed events must carry trigger_name.
    completed_names: set[str] = set()
    for event in completed:
        name = event.payload.get("trigger_name", "")
        ts = event.payload.get("activated_at", event.timestamp)
        if name:
            completed_names.add(f"{name}::{ts}")

    pending: list[dict] = []
    for event in fired:
        name = event.payload.get("trigger_name", "")
        ts = event.payload.get("timestamp", event.timestamp)
        key = f"{name}::{ts}"
        if key not in completed_names:
            # Enrich with event metadata
            activation: dict = dict(event.payload)
            activation["event_id"] = event.id
            activation["fired_at"] = event.timestamp
            pending.append(activation)

    return pending


def get_activation_summary(db_path: str = "kaits.db") -> str:
    """Build a summary of pending trigger activations for the watchdog's evaluation."""
    pending = get_pending_activations(db_path)
    if not pending:
        return "No pending trigger activations."

    lines: list[str] = [f"{len(pending)} pending trigger activation(s):"]
    for act in pending:
        trigger_name = act.get("trigger_name", "(unknown)")
        process_ref = act.get("process_ref", "(unknown)")
        fired_at = act.get("fired_at", "")
        lines.append(f"  - {trigger_name} | process: {process_ref} | fired: {fired_at}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Heartbeat evaluation
# ---------------------------------------------------------------------------


async def evaluate_for_heartbeat(agent_name: str, db_path: str = "kaits.db") -> str | None:
    """Heartbeat evaluation function for the process watchdog.

    Called by the heartbeat scheduler on each tick. Returns None if
    no pending activations (HEARTBEAT_OK), or a summary of what needs attention.
    """
    pending = get_pending_activations(db_path)
    if not pending:
        return None  # HEARTBEAT_OK

    return get_activation_summary(db_path)

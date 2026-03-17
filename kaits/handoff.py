"""Agent-to-agent handoff protocol (BACK-023, DEC-005, DEC-026).

A handoff is a structured task transition between agents. It answers the
question: "I finished my part — here is what I did and what you need to
know to continue."

Key design decisions:
- Handoffs are NOT a separate DB table. They are task transitions with
  rich event log entries. The event log captures the full handoff history.
- A handoff updates task.target (who should work on it next) and fires
  three possible events: handoff_created, handoff_accepted, handoff_rejected.
- This is distinct from initial assignment (PM → agent). A handoff is a
  mid-flight transfer (agent A → agent B) after Agent A has done their part.

Typical usage::

    # Agent A finishes implementation, hands off to QA
    handoff = create_handoff(
        task_id=42,
        from_agent="developer",
        to_agent="qa-engineer",
        summary="Implementation complete — all unit tests passing",
        context="See kaits/handoff.py. Edge case: empty artifact list handled.",
        artifacts=["kaits/handoff.py", "tests/test_handoff.py"],
    )

    # QA accepts and begins work
    accept_handoff(task_id=42, agent_name="qa-engineer")

    # Or QA rejects with a reason
    reject_handoff(task_id=42, agent_name="qa-engineer", reason="Needs regression tests first")
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from kaits.db import load_task, update_task
from kaits.event_log import (
    EVENT_HANDOFF_ACCEPTED,
    EVENT_HANDOFF_CREATED,
    EVENT_HANDOFF_REJECTED,
    EVENT_TASK_ASSIGNED,
    append_event,
    load_events_by_task,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Handoff dataclass
# ---------------------------------------------------------------------------


@dataclass
class Handoff:
    """A structured handoff between agents.

    Represents the act of Agent A completing their portion of a task and
    passing it to Agent B with full context. The handoff is recorded as
    event log entries on the underlying task — there is no separate DB row.
    """

    task_id: int
    from_agent: str  # agent completing their part
    to_agent: str  # agent receiving the work
    summary: str  # what was done (brief, human-readable)
    context: str = ""  # what the next agent needs to know (can be long)
    artifacts: list[str] = field(default_factory=list)  # file paths, URLs, references
    status: str = "pending"  # pending, accepted, rejected


# ---------------------------------------------------------------------------
# Handoff operations
# ---------------------------------------------------------------------------


def create_handoff(
    task_id: int,
    from_agent: str,
    to_agent: str,
    summary: str,
    context: str = "",
    artifacts: list[str] | None = None,
    db_path: str = "kaits.db",
) -> Handoff | None:
    """Create a handoff: update task target, log events, return the Handoff.

    Returns None if the task does not exist.

    Side effects:
    - Updates task.target to to_agent
    - Sets task.status to "assigned" (ready for the receiving agent)
    - Appends EVENT_HANDOFF_CREATED to the event log
    - Appends EVENT_TASK_ASSIGNED to the event log (new assignment)
    """
    task = load_task(task_id, db_path)
    if task is None:
        logger.warning("create_handoff: task %d not found", task_id)
        return None

    artifact_list = artifacts or []

    # Update task to reflect new target
    update_task(
        task_id,
        {"target": to_agent, "status": "assigned"},
        db_path,
    )

    # Log the handoff creation with full context
    append_event(
        EVENT_HANDOFF_CREATED,
        source=from_agent,
        task_id=task_id,
        agent_id=from_agent,
        payload={
            "from_agent": from_agent,
            "to_agent": to_agent,
            "summary": summary,
            "context": context,
            "artifacts": artifact_list,
            "previous_target": task.target,
        },
        db_path=db_path,
    )

    # Log the assignment transition
    append_event(
        EVENT_TASK_ASSIGNED,
        source=from_agent,
        task_id=task_id,
        agent_id=to_agent,
        payload={
            "target": to_agent,
            "assigned_by": from_agent,
            "via": "handoff",
            "requires_human_review": task.requires_human_review,
        },
        db_path=db_path,
    )

    logger.info("Handoff created: task %d from %s to %s", task_id, from_agent, to_agent)
    return Handoff(
        task_id=task_id,
        from_agent=from_agent,
        to_agent=to_agent,
        summary=summary,
        context=context,
        artifacts=artifact_list,
        status="pending",
    )


def accept_handoff(
    task_id: int,
    agent_name: str,
    db_path: str = "kaits.db",
) -> bool:
    """Accept a handoff: transition task to executing.

    The receiving agent calls this to signal they are starting work.
    Returns False if the task does not exist.

    Side effects:
    - Sets task.status to "executing"
    - Appends EVENT_HANDOFF_ACCEPTED to the event log
    """
    task = load_task(task_id, db_path)
    if task is None:
        logger.warning("accept_handoff: task %d not found", task_id)
        return False

    update_task(task_id, {"status": "executing"}, db_path)

    append_event(
        EVENT_HANDOFF_ACCEPTED,
        source=agent_name,
        task_id=task_id,
        agent_id=agent_name,
        payload={"agent": agent_name},
        db_path=db_path,
    )

    logger.info("Handoff accepted: task %d by %s", task_id, agent_name)
    return True


def reject_handoff(
    task_id: int,
    agent_name: str,
    reason: str,
    db_path: str = "kaits.db",
) -> bool:
    """Reject a handoff: return task to assigned status with original agent.

    The receiving agent calls this when they cannot or will not accept the
    work (e.g., missing context, wrong scope, blocked dependency).

    Returns False if the task does not exist.

    Side effects:
    - Reads the most recent handoff_created event to find the original agent
    - Sets task.target back to the sending agent (from_agent in handoff)
    - Sets task.status to "assigned"
    - Appends EVENT_HANDOFF_REJECTED to the event log
    """
    task = load_task(task_id, db_path)
    if task is None:
        logger.warning("reject_handoff: task %d not found", task_id)
        return False

    # Find the most recent handoff_created event to get the original from_agent
    events = load_events_by_task(task_id, db_path)
    handoff_events = [e for e in events if e.event_type == EVENT_HANDOFF_CREATED]
    original_agent = ""
    if handoff_events:
        latest = handoff_events[-1]
        original_agent = latest.payload.get("from_agent", "")

    # Return task to the sending agent
    updates: dict[str, object] = {"status": "assigned"}
    if original_agent:
        updates["target"] = original_agent

    update_task(task_id, updates, db_path)

    append_event(
        EVENT_HANDOFF_REJECTED,
        source=agent_name,
        task_id=task_id,
        agent_id=agent_name,
        payload={
            "agent": agent_name,
            "reason": reason,
            "returned_to": original_agent,
        },
        db_path=db_path,
    )

    logger.info("Handoff rejected: task %d by %s — reason: %s", task_id, agent_name, reason)
    return True

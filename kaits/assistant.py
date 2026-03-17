"""Personal assistant — the user's primary contact into the virtual organization (DEC-024, DEC-026).

The personal assistant is an architecturally privileged agent that:
- Serves as the single entry point for the user into kaits
- Manages task intake: helps refine ideas into proper task briefings
- Delegates work: assigns tasks to automation agents or flags for subscription review
- Runs in dual mode: subscription (human-interactive) or automation (heartbeat)
- Monitors background agent progress and surfaces results

The assistant bridges the subscription/automation boundary (DEC-026) —
it's the only agent that naturally operates in both modes.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from kaits.agents import AgentDefinition
from kaits.db import (
    load_all_tasks,
    load_task,
    save_task,
    update_task,
)
from kaits.event_log import (
    EVENT_REVIEW_REQUESTED,
    EVENT_TASK_ASSIGNED,
    EVENT_TASK_CREATED,
    append_event,
)
from kaits.tasks import TaskDefinition, validate_task_data

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Assistant configuration
# ---------------------------------------------------------------------------

ASSISTANT_AGENT_NAME = "personal-assistant"

# Default agent definition for the personal assistant
DEFAULT_ASSISTANT_DEF = AgentDefinition(
    name=ASSISTANT_AGENT_NAME,
    role="Personal Assistant",
    goal="Help the user manage their virtual organization by refining ideas into tasks, "
    "delegating work to the right agents, and surfacing results.",
    level="senior",
    autonomy="guided",
    agent_class="subscription",  # interactive by default, heartbeat in automation mode
    system_prompt=(
        "You are the user's personal assistant in kaits — an AI agent orchestrator. "
        "Your primary role is to help the user describe and refine tasks, then delegate "
        "them to the right agents in the organization. You are the single entry point "
        "for all work. Be concise, task-oriented, and proactive about structuring work."
    ),
    traits="Organized, proactive, task-oriented, concise",
    dispositions="Bias toward action, preference for structured output, low tolerance for ambiguity",
    guidelines="Always create a proper task briefing before delegating. "
    "Flag tasks that need human review. Never execute subscription-targeted "
    "tasks without explicit human approval.",
)


# ---------------------------------------------------------------------------
# Task intake — refine ideas into proper tasks
# ---------------------------------------------------------------------------


def create_task_from_input(
    title: str,
    goal: str,
    description: str = "",
    target: str = "",
    priority: str = "medium",
    source: str = "human",
    requires_human_review: bool = False,
    parent_id: int | None = None,
    db_path: str = "kaits.db",
) -> tuple[int | None, list[str]]:
    """Create a task with validation and event logging.

    Returns (task_id, errors). If errors is non-empty, task_id is None.
    """
    data = {
        "title": title,
        "goal": goal,
        "source": source,
    }
    errors = validate_task_data(data)
    if errors:
        return None, errors

    status = "assigned" if target else "draft"
    task = TaskDefinition(
        title=title.strip(),
        goal=goal.strip(),
        description=description.strip(),
        source=source,
        target=target,
        requires_human_review=requires_human_review,
        priority=priority,
        status=status,
        parent_id=parent_id,
    )

    task_id = save_task(task, db_path)

    # Log creation event
    append_event(
        EVENT_TASK_CREATED,
        source=source,
        task_id=task_id,
        agent_id=ASSISTANT_AGENT_NAME,
        payload={
            "title": title,
            "target": target,
            "priority": priority,
            "requires_human_review": requires_human_review,
        },
        db_path=db_path,
    )

    # If targeted at a subscription agent, flag for review
    if requires_human_review and status == "assigned":
        append_event(
            EVENT_REVIEW_REQUESTED,
            source=ASSISTANT_AGENT_NAME,
            task_id=task_id,
            payload={"reason": "Task targets subscription agent — human review required"},
            db_path=db_path,
        )

    return task_id, []


def assign_task(
    task_id: int,
    target: str,
    requires_human_review: bool = False,
    db_path: str = "kaits.db",
) -> bool:
    """Assign a task to a target agent with event logging."""
    task = load_task(task_id, db_path)
    if task is None:
        return False

    updates: dict[str, Any] = {
        "target": target,
        "status": "assigned",
        "requires_human_review": requires_human_review,
    }
    success = update_task(task_id, updates, db_path)

    if success:
        append_event(
            EVENT_TASK_ASSIGNED,
            source=ASSISTANT_AGENT_NAME,
            task_id=task_id,
            payload={"target": target, "requires_human_review": requires_human_review},
            db_path=db_path,
        )

        if requires_human_review:
            append_event(
                EVENT_REVIEW_REQUESTED,
                source=ASSISTANT_AGENT_NAME,
                task_id=task_id,
                payload={"reason": "Task assigned to subscription agent — human review required"},
                db_path=db_path,
            )

    return success


# ---------------------------------------------------------------------------
# Task overview — what the assistant sees on each heartbeat or session
# ---------------------------------------------------------------------------


@dataclass
class TaskSummary:
    """Summary of the current task landscape for the assistant."""

    total: int = 0
    drafts: int = 0
    assigned: int = 0
    executing: int = 0
    in_review: int = 0
    completed: int = 0
    failed: int = 0
    needing_review: int = 0
    tasks_by_target: dict[str, int] = field(default_factory=dict)


def get_task_summary(db_path: str = "kaits.db") -> TaskSummary:
    """Build a summary of all tasks for the assistant's evaluation."""
    tasks = load_all_tasks(db_path)
    summary = TaskSummary(total=len(tasks))

    for t in tasks:
        if t.status == "draft":
            summary.drafts += 1
        elif t.status == "assigned":
            summary.assigned += 1
        elif t.status == "executing":
            summary.executing += 1
        elif t.status == "in_review":
            summary.in_review += 1
        elif t.status == "completed":
            summary.completed += 1
        elif t.status == "failed":
            summary.failed += 1

        if t.requires_human_review and t.status in ("ready", "in_review"):
            summary.needing_review += 1

        if t.target:
            summary.tasks_by_target[t.target] = summary.tasks_by_target.get(t.target, 0) + 1

    return summary


async def evaluate_for_heartbeat(agent_name: str, db_path: str = "kaits.db") -> str | None:
    """Heartbeat evaluation function for the personal assistant.

    Called by the heartbeat scheduler on each tick. Returns None if
    no action needed (HEARTBEAT_OK), or a description of what was done.
    """
    summary = get_task_summary(db_path)

    actions: list[str] = []

    # Flag tasks needing attention
    if summary.needing_review > 0:
        actions.append(f"{summary.needing_review} task(s) awaiting human review")

    if summary.failed > 0:
        actions.append(f"{summary.failed} task(s) in failed state")

    if summary.drafts > 0:
        actions.append(f"{summary.drafts} draft task(s) need refinement or assignment")

    if not actions:
        return None  # HEARTBEAT_OK

    return "; ".join(actions)

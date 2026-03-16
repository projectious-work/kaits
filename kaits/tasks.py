"""Task definition — dataclass and validation for the task model."""

from dataclasses import dataclass, field
from typing import Any

# Valid task statuses (lifecycle).
VALID_STATUSES = ("created", "assigned", "running", "paused", "completed", "failed")

# Valid priority levels.
VALID_PRIORITIES = ("low", "medium", "high", "critical")


@dataclass
class TaskDefinition:
    """A tracked unit of work assigned to an agent."""

    # Identity
    title: str
    goal: str

    # Assignment
    assignee: str = ""  # agent name (empty = unassigned)
    priority: str = "medium"
    status: str = "created"

    # Hierarchy (BACK-022 will use parent_id)
    parent_id: int | None = None

    # Context and acceptance
    context: str = ""  # relevant files, prior outputs, references
    acceptance_criteria: str = ""  # how to decide if the output is good enough

    # DB identity
    id: int | None = None
    created_at: str = ""
    updated_at: str = ""


def validate_task_data(data: dict[str, Any]) -> list[str]:
    """Validate raw task data dict. Returns a list of error strings (empty = valid)."""
    errors: list[str] = []
    if not data.get("title", "").strip():
        errors.append("Title is required.")
    if not data.get("goal", "").strip():
        errors.append("Goal is required.")
    status = data.get("status", "created")
    if status not in VALID_STATUSES:
        errors.append(f"Invalid status '{status}', must be one of {VALID_STATUSES}")
    priority = data.get("priority", "medium")
    if priority not in VALID_PRIORITIES:
        errors.append(f"Invalid priority '{priority}', must be one of {VALID_PRIORITIES}")
    return errors


def task_to_db_row(task: TaskDefinition) -> dict[str, Any]:
    """Convert a TaskDefinition to a dict suitable for DB insertion."""
    return {
        "title": task.title,
        "goal": task.goal,
        "assignee": task.assignee,
        "priority": task.priority,
        "status": task.status,
        "parent_id": task.parent_id,
        "context": task.context,
        "acceptance_criteria": task.acceptance_criteria,
    }


def task_from_db_row(row: Any) -> TaskDefinition:
    """Construct a TaskDefinition from a sqlite3.Row."""
    return TaskDefinition(
        id=row["id"],
        title=row["title"],
        goal=row["goal"],
        assignee=row["assignee"],
        priority=row["priority"],
        status=row["status"],
        parent_id=row["parent_id"],
        context=row["context"],
        acceptance_criteria=row["acceptance_criteria"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )

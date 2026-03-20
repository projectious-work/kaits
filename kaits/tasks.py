"""Task definition — dataclass and validation for the unified task model (DEC-026).

The task model is the central data structure in kaits. Every unit of work —
whether created by a human, an automation agent, or a subscription agent —
is a task with a structured description (the "briefing"), a source (who
created it), a target (who executes it), and a human-review flag.
"""

import json
from dataclasses import dataclass, field
from typing import Any

# Valid task statuses (lifecycle per DEC-026).
# draft:      idea captured, description incomplete
# ready:      briefing complete, awaiting assignment or review
# assigned:   target agent selected, not yet started
# in_review:  awaiting human review (mandatory for subscription-targeted tasks)
# executing:  agent is actively working
# paused:     execution paused (human or system)
# completed:  acceptance criteria met
# failed:     execution failed or rejected
VALID_STATUSES = (
    "draft",
    "ready",
    "assigned",
    "in_review",
    "executing",
    "paused",
    "completed",
    "failed",
)

# Valid priority levels.
VALID_PRIORITIES = ("low", "medium", "high", "critical")

# Valid agent classes for the target field context.
VALID_AGENT_CLASSES = ("automation", "subscription")


@dataclass
class TaskDefinition:
    """A tracked unit of work in the unified task model (DEC-026).

    Every task has a structured description (the "briefing"), a source
    (who created it), a target (who should execute it), and a flag
    indicating whether human review is required before execution.
    """

    # Identity
    title: str
    goal: str

    # Briefing — structured description (DEC-026: briefing-first standard)
    description: str = ""  # scope, context, approach — the "briefing"
    acceptance_criteria: str = ""  # how to decide if output is good enough
    context: str = ""  # relevant files, prior outputs, references

    # Source and target (DEC-026)
    source: str = ""  # who created: "human", agent name, or empty
    target: str = ""  # who executes: agent name or empty (unassigned)
    requires_human_review: bool = False  # mandatory True if target is subscription agent

    # Assignment
    priority: str = "medium"
    status: str = "draft"

    # Trigger hooks (BACK-053) — comma-separated trigger names, e.g. "/release,/quality-gate"
    triggers: str = ""

    # Hierarchy (BACK-022)
    parent_id: int | None = None

    # Project (BACK-052)
    project_id: int | None = None

    # Capability requirement profile (BACK-075) — JSON dict serialised in DB
    requirement_scores: dict[str, float] = field(default_factory=dict)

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
    status = data.get("status", "draft")
    if status not in VALID_STATUSES:
        errors.append(f"Invalid status '{status}', must be one of {VALID_STATUSES}")
    priority = data.get("priority", "medium")
    if priority not in VALID_PRIORITIES:
        errors.append(f"Invalid priority '{priority}', must be one of {VALID_PRIORITIES}")
    # DEC-026: subscription-targeted tasks must require human review
    agent_class = data.get("target_agent_class", "")
    requires_review = data.get("requires_human_review", False)
    if agent_class == "subscription" and not requires_review:
        errors.append("Tasks targeting subscription agents must require human review.")
    # Source should be set on creation
    if not data.get("source", "").strip():
        errors.append("Source is required (who created this task).")
    return errors


def task_to_db_row(task: TaskDefinition) -> dict[str, Any]:
    """Convert a TaskDefinition to a dict suitable for DB insertion."""
    return {
        "title": task.title,
        "goal": task.goal,
        "description": task.description,
        "acceptance_criteria": task.acceptance_criteria,
        "context": task.context,
        "source": task.source,
        "target": task.target,
        "requires_human_review": 1 if task.requires_human_review else 0,
        "priority": task.priority,
        "status": task.status,
        "triggers": task.triggers,
        "parent_id": task.parent_id,
        "project_id": task.project_id,
        "requirement_scores": json.dumps(task.requirement_scores),
    }


def task_from_db_row(row: Any) -> TaskDefinition:
    """Construct a TaskDefinition from a sqlite3.Row."""
    row_dict = dict(row)
    raw_scores = row_dict.get("requirement_scores", "{}")
    try:
        requirement_scores: dict[str, float] = json.loads(raw_scores) if raw_scores else {}
    except (json.JSONDecodeError, TypeError):
        requirement_scores = {}
    return TaskDefinition(
        id=row_dict["id"],
        title=row_dict["title"],
        goal=row_dict["goal"],
        description=row_dict["description"],
        acceptance_criteria=row_dict["acceptance_criteria"],
        context=row_dict["context"],
        source=row_dict["source"],
        target=row_dict["target"],
        requires_human_review=bool(row_dict["requires_human_review"]),
        priority=row_dict["priority"],
        status=row_dict["status"],
        triggers=row_dict.get("triggers", ""),
        parent_id=row_dict["parent_id"],
        project_id=row_dict.get("project_id"),
        requirement_scores=requirement_scores,
        created_at=row_dict["created_at"],
        updated_at=row_dict["updated_at"],
    )

"""Hierarchical task tree — decomposition, subtree queries, and aggregate status.

Builds on the flat task CRUD in kaits/db.py. Tasks form a tree via parent_id.
A parent task's status is derived from its children's statuses.
"""

from __future__ import annotations

from kaits.db import load_task, save_task, update_task
from kaits.tasks import TaskDefinition

# Maximum nesting depth to prevent infinite recursion.
MAX_DEPTH = 5


def load_children(parent_id: int, db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load direct children of a task."""

    from kaits.db import _connect
    from kaits.tasks import task_from_db_row

    with _connect(db_path) as conn:
        cursor = conn.execute(
            "SELECT * FROM tasks WHERE parent_id = ? ORDER BY id ASC",
            (parent_id,),
        )
        return [task_from_db_row(row) for row in cursor]


def load_subtree(root_id: int, db_path: str = "kaits.db") -> dict[str, object]:
    """Load a task and all its descendants as a nested dict.

    Returns::

        {
            "task": TaskDefinition,
            "children": [
                {"task": TaskDefinition, "children": [...]},
                ...
            ]
        }

    Returns an empty dict if the root task does not exist.
    """
    return _load_subtree_recursive(root_id, db_path, depth=0)


def _load_subtree_recursive(task_id: int, db_path: str, depth: int) -> dict[str, object]:
    """Recursively build the subtree, respecting MAX_DEPTH."""
    if depth > MAX_DEPTH:
        return {}
    task = load_task(task_id, db_path)
    if task is None:
        return {}
    children = load_children(task_id, db_path)
    child_trees = [_load_subtree_recursive(c.id, db_path, depth + 1) for c in children if c.id is not None]
    return {
        "task": task,
        "children": [ct for ct in child_trees if ct],
    }


def decompose_task(
    parent_id: int,
    subtasks: list[dict[str, str]],
    db_path: str = "kaits.db",
) -> list[int]:
    """Create child tasks under a parent from a list of subtask specs.

    Each subtask dict should have at least ``title`` and ``goal``.
    Optional keys: ``target``, ``source``, ``priority``.

    Returns list of created child task IDs.
    Raises ValueError if parent does not exist or max depth is exceeded.
    """
    parent = load_task(parent_id, db_path)
    if parent is None:
        raise ValueError(f"Parent task {parent_id} does not exist")

    # Check depth
    depth = _get_depth(parent, db_path)
    if depth >= MAX_DEPTH:
        raise ValueError(f"Maximum task nesting depth ({MAX_DEPTH}) exceeded")

    child_ids: list[int] = []
    for spec in subtasks:
        child = TaskDefinition(
            title=spec.get("title", ""),
            goal=spec.get("goal", ""),
            source=spec.get("source", parent.source),
            target=spec.get("target", parent.target),
            priority=spec.get("priority", parent.priority),
            requires_human_review=parent.requires_human_review,
            parent_id=parent_id,
        )
        child_id = save_task(child, db_path)
        child_ids.append(child_id)

    return child_ids


def _get_depth(task: TaskDefinition, db_path: str) -> int:
    """Calculate the depth of a task in the tree (root = 0)."""
    depth = 0
    current = task
    while current.parent_id is not None:
        depth += 1
        parent = load_task(current.parent_id, db_path)
        if parent is None:
            break
        current = parent
        if depth > MAX_DEPTH:
            break
    return depth


def compute_aggregate_status(task_id: int, db_path: str = "kaits.db") -> str:
    """Derive a parent task's status from its children.

    Rules:
    - No children → the task's own status (leaf task)
    - All children completed → "completed"
    - Any child failed → "failed"
    - Any child executing → "executing"
    - Any child in_review → "in_review"
    - Any child paused → "paused"
    - Any child assigned → "assigned"
    - Any child ready → "ready"
    - Otherwise → "draft"
    """
    children = load_children(task_id, db_path)
    if not children:
        task = load_task(task_id, db_path)
        return task.status if task else "draft"

    statuses = [c.status for c in children]

    if all(s == "completed" for s in statuses):
        return "completed"
    if any(s == "failed" for s in statuses):
        return "failed"
    if any(s == "executing" for s in statuses):
        return "executing"
    if any(s == "in_review" for s in statuses):
        return "in_review"
    if any(s == "paused" for s in statuses):
        return "paused"
    if any(s == "assigned" for s in statuses):
        return "assigned"
    if any(s == "ready" for s in statuses):
        return "ready"
    return "draft"


def sync_parent_status(task_id: int, db_path: str = "kaits.db") -> str | None:
    """Recompute and update a task's parent status based on children.

    Call this after updating a child task's status. Walks up the tree
    to propagate changes. Returns the new parent status, or None if
    the task has no parent.
    """
    task = load_task(task_id, db_path)
    if task is None or task.parent_id is None:
        return None

    parent_id = task.parent_id
    new_status = compute_aggregate_status(parent_id, db_path)
    update_task(parent_id, {"status": new_status}, db_path)

    # Propagate up the tree
    parent = load_task(parent_id, db_path)
    if parent is not None and parent.parent_id is not None:
        sync_parent_status(parent_id, db_path)

    return new_status

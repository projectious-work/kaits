"""Task state — manages task list, creation, and status updates (DEC-026)."""

import asyncio
import logging
import sqlite3

import reflex as rx

from kaits.config import settings
from kaits.db import (
    init_db,
    load_all_agents_from_db,
    load_all_tasks,
    save_task,
    update_task,
)
from kaits.tasks import TaskDefinition, validate_task_data

logger = logging.getLogger(__name__)


def _task_ui_dict(task: TaskDefinition) -> dict[str, str]:
    """Convert a TaskDefinition to a serialisable dict for UI rendering."""
    return {
        "id": str(task.id or 0),
        "title": task.title,
        "goal": task.goal,
        "description": task.description,
        "source": task.source or "(unknown)",
        "target": task.target or "(unassigned)",
        "requires_human_review": "yes" if task.requires_human_review else "no",
        "priority": task.priority,
        "status": task.status,
        "parent_id": str(task.parent_id or ""),
        "created_at": task.created_at[:10] if task.created_at else "",
    }


class TaskState(rx.State):
    """State for the unified task panel (DEC-026)."""

    # Task list (loaded from DB)
    _tasks: list[TaskDefinition] = []

    # Agent names for target dropdown
    _agent_names: list[str] = []

    # Filter
    status_filter: str = "all"

    # Create dialog
    show_create: bool = False
    new_title: str = ""
    new_goal: str = ""
    new_description: str = ""
    new_target: str = ""
    new_priority: str = "medium"
    create_errors: list[str] = []

    # DB path
    _db_path: str = settings.db_path

    @rx.var
    def tasks_list(self) -> list[dict[str, str]]:
        """Filtered task list for UI display."""
        tasks = self._tasks
        if self.status_filter != "all":
            tasks = [t for t in tasks if t.status == self.status_filter]
        return [_task_ui_dict(t) for t in tasks]

    @rx.var
    def task_counts(self) -> dict[str, str]:
        """Count of tasks by status."""
        counts: dict[str, int] = {"all": len(self._tasks)}
        for t in self._tasks:
            counts[t.status] = counts.get(t.status, 0) + 1
        return {k: str(v) for k, v in counts.items()}

    @rx.var
    def review_count(self) -> str:
        """Count of tasks needing human review."""
        count = sum(
            1 for t in self._tasks
            if t.requires_human_review and t.status in ("ready", "in_review")
        )
        return str(count)

    @rx.var
    def agent_name_options(self) -> list[str]:
        """Agent names for the target dropdown."""
        return ["(unassigned)", *self._agent_names]

    async def on_load(self) -> None:
        """Load tasks and agent names from DB."""
        await asyncio.to_thread(init_db, self._db_path)
        self._tasks = await asyncio.to_thread(load_all_tasks, self._db_path)
        agents = await asyncio.to_thread(load_all_agents_from_db, self._db_path)
        self._agent_names = sorted(agents.keys())

    # Explicit setters
    def set_new_title(self, value: str) -> None:
        self.new_title = value

    def set_new_goal(self, value: str) -> None:
        self.new_goal = value

    def set_new_description(self, value: str) -> None:
        self.new_description = value

    def set_new_target(self, value: str) -> None:
        self.new_target = value

    def set_new_priority(self, value: str) -> None:
        self.new_priority = value

    def set_status_filter(self, value: str) -> None:
        self.status_filter = value

    def open_create(self) -> None:
        """Open the task creation dialog."""
        self.show_create = True
        self.new_title = ""
        self.new_goal = ""
        self.new_description = ""
        self.new_target = ""
        self.new_priority = "medium"
        self.create_errors = []

    def close_create(self) -> None:
        """Close the task creation dialog."""
        self.show_create = False

    async def create_task(self) -> None:
        """Validate and save a new task (DEC-026 unified model)."""
        self.create_errors = []
        target = self.new_target if self.new_target != "(unassigned)" else ""
        data = {
            "title": self.new_title,
            "goal": self.new_goal,
            "source": "human",
        }
        errors = validate_task_data(data)
        if errors:
            self.create_errors = errors
            return

        task = TaskDefinition(
            title=self.new_title.strip(),
            goal=self.new_goal.strip(),
            description=self.new_description.strip(),
            source="human",
            target=target,
            priority=self.new_priority,
            status="assigned" if target else "draft",
        )

        try:
            await asyncio.to_thread(save_task, task, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to save task")
            self.create_errors.append("Failed to save task.")
            return

        self.show_create = False
        self._tasks = await asyncio.to_thread(load_all_tasks, self._db_path)

    async def update_status(self, task_id_and_status: list[str]) -> None:
        """Update a task's status. Receives [task_id, new_status]."""
        task_id = int(task_id_and_status[0])
        new_status = task_id_and_status[1]
        try:
            await asyncio.to_thread(update_task, task_id, {"status": new_status}, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to update task status")
            return
        self._tasks = await asyncio.to_thread(load_all_tasks, self._db_path)

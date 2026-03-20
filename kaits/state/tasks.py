"""Task state — manages task list, creation, and status updates (DEC-026)."""

import asyncio
import logging
import sqlite3

import reflex as rx

from kaits.config import settings
from kaits.db import (
    init_db,
    load_all_agents_from_db,
    load_all_projects,
    load_all_tasks,
    save_task,
    update_task,
)
from kaits.event_log import (
    EVENT_FEEDBACK_NEGATIVE,
    EVENT_FEEDBACK_POSITIVE,
    EVENT_TASK_CREATED,
    EVENT_TASK_UPDATED,
    EVENT_TEMPLATE_APPLIED,
    append_event,
    replay_task_events,
)
from kaits.hooks import activate_trigger
from kaits.process_templates import (
    ProcessTemplate,
    apply_template,
    get_template_registry,
    load_templates_from_dir,
)
from kaits.projects import ProjectDefinition
from kaits.state.notifications import NotificationState
from kaits.tasks import TaskDefinition, validate_task_data

logger = logging.getLogger(__name__)


def _task_ui_dict(task: TaskDefinition) -> dict[str, str]:
    """Convert a TaskDefinition to a serialisable dict for UI rendering."""
    return {
        "id": str(task.id or 0),
        "title": task.title,
        "goal": task.goal,
        "description": task.description,
        "acceptance_criteria": task.acceptance_criteria,
        "context": task.context,
        "source": task.source or "(unknown)",
        "target": task.target or "(unassigned)",
        "requires_human_review": "yes" if task.requires_human_review else "no",
        "priority": task.priority,
        "status": task.status,
        "triggers": task.triggers,
        "project_id": str(task.project_id or ""),
        "parent_id": str(task.parent_id or ""),
        "created_at": task.created_at[:10] if task.created_at else "",
    }


def _event_ui_dict(event: dict) -> dict[str, str]:
    """Convert an event dict from replay_task_events to a UI-safe dict."""
    payload = event.get("payload", {})
    summary = ", ".join(f"{k}={v}" for k, v in payload.items()) if payload else ""
    return {
        "timestamp": event.get("timestamp", "")[:19].replace("T", " "),
        "event_type": event.get("event_type", ""),
        "source": event.get("source", ""),
        "summary": summary,
    }


class TaskState(rx.State):
    """State for the unified task panel (DEC-026)."""

    # Task list (loaded from DB)
    _tasks: list[TaskDefinition] = []

    # Agent names and classes for target dropdown / auto-review
    _agent_names: list[str] = []
    _agent_classes: dict[str, str] = {}

    # Projects for project selector
    _projects: list[ProjectDefinition] = []

    # Filter
    status_filter: str = "all"
    review_filter: bool = False

    # Detail panel
    selected_task_id: str = ""
    selected_task_events: list[dict[str, str]] = []

    # Create dialog
    show_create: bool = False
    new_title: str = ""
    new_goal: str = ""
    new_description: str = ""
    new_acceptance_criteria: str = ""
    new_context: str = ""
    new_target: str = ""
    new_priority: str = "medium"
    new_requires_review: bool = False
    new_triggers: str = ""
    new_project_id: str = ""
    new_template_name: str = ""
    create_errors: list[str] = []

    # Process templates (BACK-055)
    _templates: list[ProcessTemplate] = []
    _agents_dict: dict[str, object] = {}  # AgentDefinition objects for routing

    # DB path
    _db_path: str = settings.db_path

    @rx.var
    def tasks_list(self) -> list[dict[str, str]]:
        """Filtered task list for UI display."""
        tasks = self._tasks
        if self.review_filter:
            tasks = [t for t in tasks if t.requires_human_review and t.status in ("ready", "in_review")]
        elif self.status_filter != "all":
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
        count = sum(1 for t in self._tasks if t.requires_human_review and t.status in ("ready", "in_review"))
        return str(count)

    @rx.var
    def agent_name_options(self) -> list[str]:
        """Agent names for the target dropdown."""
        return ["(unassigned)", *self._agent_names]

    @rx.var
    def project_options(self) -> list[str]:
        """Active project names for the project selector dropdown."""
        return ["(no project)", *[p.name for p in self._projects if p.status == "active"]]

    @rx.var
    def template_options(self) -> list[str]:
        """Template names for the template picker dropdown."""
        return ["(no template)", *[t.name for t in self._templates]]

    @rx.var
    def has_selected_task(self) -> bool:
        """Whether a task is selected for detail view."""
        return self.selected_task_id != ""

    @rx.var
    def selected_task(self) -> dict[str, str]:
        """The currently selected task as a UI dict."""
        if not self.selected_task_id:
            return {}
        for t in self._tasks:
            if str(t.id) == self.selected_task_id:
                return _task_ui_dict(t)
        return {}

    @rx.var
    def target_is_subscription(self) -> bool:
        """Whether the selected target agent is a subscription agent."""
        target = self.new_target
        if not target or target == "(unassigned)":
            return False
        return self._agent_classes.get(target, "automation") == "subscription"

    async def on_load(self) -> None:
        """Load tasks, agents, projects, and templates from DB."""
        await asyncio.to_thread(init_db, self._db_path)
        self._tasks = await asyncio.to_thread(load_all_tasks, self._db_path)
        agents = await asyncio.to_thread(load_all_agents_from_db, self._db_path)
        self._agent_names = sorted(agents.keys())
        self._agent_classes = {name: a.agent_class for name, a in agents.items()}
        self._agents_dict = agents  # type: ignore[assignment]
        self._projects = await asyncio.to_thread(load_all_projects, self._db_path)
        # Load process templates (BACK-055)
        from pathlib import Path

        templates_dir = Path(__file__).parent.parent / "data" / "templates"
        load_templates_from_dir(templates_dir)
        self._templates = get_template_registry().list_all()
        yield NotificationState.refresh()

    # Explicit setters
    def set_new_title(self, value: str) -> None:
        self.new_title = value

    def set_new_goal(self, value: str) -> None:
        self.new_goal = value

    def set_new_description(self, value: str) -> None:
        self.new_description = value

    def set_new_acceptance_criteria(self, value: str) -> None:
        self.new_acceptance_criteria = value

    def set_new_context(self, value: str) -> None:
        self.new_context = value

    def set_new_target(self, value: str) -> None:
        self.new_target = value
        # Auto-set review flag for subscription agents
        if value and value != "(unassigned)" and self._agent_classes.get(value, "automation") == "subscription":
            self.new_requires_review = True

    def set_new_priority(self, value: str) -> None:
        self.new_priority = value

    def set_new_requires_review(self, value: bool) -> None:
        # Cannot uncheck if target is subscription agent
        if not value and self.target_is_subscription:
            return
        self.new_requires_review = value

    def set_new_triggers(self, value: str) -> None:
        self.new_triggers = value

    def set_new_project_id(self, value: str) -> None:
        self.new_project_id = value

    def set_new_template_name(self, value: str) -> None:
        self.new_template_name = value

    def set_status_filter(self, value: str) -> None:
        self.status_filter = value
        self.review_filter = False

    def set_review_filter(self) -> None:
        """Toggle the review-only filter."""
        self.review_filter = not self.review_filter
        if self.review_filter:
            self.status_filter = "all"

    def open_create(self) -> None:
        """Open the task creation dialog."""
        self.show_create = True
        self.new_title = ""
        self.new_goal = ""
        self.new_description = ""
        self.new_acceptance_criteria = ""
        self.new_context = ""
        self.new_target = ""
        self.new_priority = "medium"
        self.new_requires_review = False
        self.new_triggers = ""
        self.new_project_id = ""
        self.new_template_name = ""
        self.create_errors = []

    def close_create(self) -> None:
        """Close the task creation dialog."""
        self.show_create = False

    async def select_task(self, task_id: str) -> None:
        """Select a task to show in the detail panel."""
        self.selected_task_id = task_id
        try:
            events = await asyncio.to_thread(replay_task_events, int(task_id), self._db_path)
            self.selected_task_events = [_event_ui_dict(e) for e in events]
        except (ValueError, sqlite3.DatabaseError):
            logger.exception("Failed to load task events")
            self.selected_task_events = []

    def deselect_task(self) -> None:
        """Close the detail panel."""
        self.selected_task_id = ""
        self.selected_task_events = []

    async def create_task(self) -> None:
        """Validate and save a new task (DEC-026 unified model)."""
        self.create_errors = []
        target = self.new_target if self.new_target != "(unassigned)" else ""

        # Auto-set review for subscription agents
        requires_review = self.new_requires_review
        if target and self._agent_classes.get(target) == "subscription":
            requires_review = True

        # Resolve project_id from selected project name
        project_id: int | None = None
        if self.new_project_id and self.new_project_id != "(no project)":
            for p in self._projects:
                if p.name == self.new_project_id:
                    project_id = p.id
                    break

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
            acceptance_criteria=self.new_acceptance_criteria.strip(),
            context=self.new_context.strip(),
            source="human",
            target=target,
            requires_human_review=requires_review,
            priority=self.new_priority,
            status="assigned" if target else "draft",
            triggers=self.new_triggers.strip(),
            project_id=project_id,
        )

        try:
            task_id = await asyncio.to_thread(save_task, task, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to save task")
            self.create_errors.append("Failed to save task.")
            return

        # Fire event log entry
        try:
            await asyncio.to_thread(
                append_event,
                EVENT_TASK_CREATED,
                "human",
                {"title": task.title, "target": task.target, "priority": task.priority},
                task_id,
                "",
                self._db_path,
            )
        except sqlite3.DatabaseError:
            logger.exception("Failed to log task creation event")

        # Apply process template if selected (BACK-055)
        if self.new_template_name and self.new_template_name != "(no template)":
            template = get_template_registry().get(self.new_template_name)
            if template is not None:
                try:
                    task.id = task_id
                    from kaits.agents import AgentDefinition

                    agents: dict[str, AgentDefinition] = self._agents_dict  # type: ignore[assignment]
                    application = apply_template(task, template, agents, "human")
                    for i, child in enumerate(application.child_tasks):
                        child_id = await asyncio.to_thread(save_task, child, self._db_path)
                        await asyncio.to_thread(
                            append_event,
                            EVENT_TEMPLATE_APPLIED,
                            "human",
                            {
                                "template_name": template.name,
                                "step_index": i,
                                "step_name": child.title,
                                "parent_task_id": task_id,
                            },
                            child_id,
                            "",
                            self._db_path,
                        )
                except Exception:
                    logger.exception("Template application failed")
                    self.create_errors.append("Parent task created, but template application failed.")

        self.show_create = False
        self._tasks = await asyncio.to_thread(load_all_tasks, self._db_path)
        yield NotificationState.refresh()

    async def update_status(self, task_id_and_status: list[str]) -> None:
        """Update a task's status. Receives [task_id, new_status]."""
        task_id = int(task_id_and_status[0])
        new_status = task_id_and_status[1]
        try:
            await asyncio.to_thread(update_task, task_id, {"status": new_status}, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to update task status")
            return

        # Fire event log entry
        try:
            await asyncio.to_thread(
                append_event,
                EVENT_TASK_UPDATED,
                "human",
                {"status": new_status},
                task_id,
                "",
                self._db_path,
            )
        except sqlite3.DatabaseError:
            logger.exception("Failed to log task update event")

        self._tasks = await asyncio.to_thread(load_all_tasks, self._db_path)

        # Fire triggers when transitioning to executing
        if new_status == "executing":
            for t in self._tasks:
                if str(t.id) == str(task_id) and t.triggers:
                    for trigger_name in t.triggers.split(","):
                        trigger_name = trigger_name.strip()
                        if trigger_name:
                            try:
                                await asyncio.to_thread(
                                    activate_trigger, trigger_name, "task-assigned", task_id, "", self._db_path
                                )
                            except Exception:
                                logger.exception("Failed to activate trigger %s", trigger_name)

        # Refresh detail panel events if this task is selected
        if self.selected_task_id == str(task_id):
            try:
                events = await asyncio.to_thread(replay_task_events, task_id, self._db_path)
                self.selected_task_events = [_event_ui_dict(e) for e in events]
            except sqlite3.DatabaseError:
                pass
        yield NotificationState.refresh()

    async def submit_feedback(self, feedback_data: list[str]) -> None:
        """Submit thumbs-up/down feedback for a task. Receives [task_id, 'positive'|'negative'].

        Positive feedback: logs EVENT_FEEDBACK_POSITIVE and awards quality_bonus XP.
        Negative feedback: logs EVENT_FEEDBACK_NEGATIVE (learning event, no XP penalty).
        """
        task_id = int(feedback_data[0])
        feedback_type = feedback_data[1]

        task = None
        for t in self._tasks:
            if t.id == task_id:
                task = t
                break
        if task is None:
            return

        event_type = EVENT_FEEDBACK_POSITIVE if feedback_type == "positive" else EVENT_FEEDBACK_NEGATIVE
        try:
            await asyncio.to_thread(
                append_event,
                event_type,
                "human",
                {"task_title": task.title, "feedback": feedback_type, "target": task.target},
                task_id,
                task.target,
                self._db_path,
            )
        except sqlite3.DatabaseError:
            logger.exception("Failed to log feedback event")
            return

        # Award XP bonus for positive feedback
        if feedback_type == "positive" and task.target:
            try:
                from kaits.db import load_agent_by_name, save_agent
                from kaits.progression import award_xp, xp_for_action

                agent = await asyncio.to_thread(load_agent_by_name, task.target, self._db_path)
                if agent is not None:
                    xp_amount = xp_for_action("quality_bonus")
                    award_xp(agent, xp_amount)
                    await asyncio.to_thread(save_agent, agent, self._db_path)
            except Exception:
                logger.exception("Failed to award XP for feedback")

        # Refresh event timeline if this task is selected
        if self.selected_task_id == str(task_id):
            try:
                events = await asyncio.to_thread(replay_task_events, task_id, self._db_path)
                self.selected_task_events = [_event_ui_dict(e) for e in events]
            except sqlite3.DatabaseError:
                pass

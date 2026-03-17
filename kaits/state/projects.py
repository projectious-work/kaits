"""Project state — manages project list, creation, and status updates (BACK-052)."""

import asyncio
import logging
import sqlite3

import reflex as rx

from kaits.config import settings
from kaits.db import (
    init_db,
    load_all_projects,
    load_tasks_by_project,
    save_project,
    update_project,
)
from kaits.projects import VALID_PROJECT_STATUSES, ProjectDefinition, validate_project_data

logger = logging.getLogger(__name__)


def _project_ui_dict(project: ProjectDefinition) -> dict[str, str]:
    """Convert a ProjectDefinition to a serialisable dict for UI rendering."""
    return {
        "id": str(project.id or 0),
        "name": project.name,
        "goal": project.goal,
        "description": project.description,
        "repo_url": project.repo_url,
        "status": project.status,
        "owner": project.owner or "(unassigned)",
        "triggers": project.triggers,
        "created_at": project.created_at[:10] if project.created_at else "",
    }


class ProjectState(rx.State):
    """State for the project management UI (BACK-052)."""

    # Project list (loaded from DB)
    _projects: list[ProjectDefinition] = []

    # DB path
    _db_path: str = settings.db_path

    # Filter
    status_filter: str = "all"

    # Create dialog
    show_create: bool = False
    new_name: str = ""
    new_goal: str = ""
    new_description: str = ""
    new_repo_url: str = ""
    new_owner: str = ""
    new_triggers: str = ""
    create_errors: list[str] = []

    # Selected project
    selected_project_id: str = ""
    selected_project_tasks: list[dict[str, str]] = []

    @rx.var
    def projects_list(self) -> list[dict[str, str]]:
        """Filtered project list for UI display."""
        projects = self._projects
        if self.status_filter != "all":
            projects = [p for p in projects if p.status == self.status_filter]
        return [_project_ui_dict(p) for p in projects]

    @rx.var
    def project_counts(self) -> dict[str, str]:
        """Count of projects by status."""
        counts: dict[str, int] = {"all": len(self._projects)}
        for p in self._projects:
            counts[p.status] = counts.get(p.status, 0) + 1
        return {k: str(v) for k, v in counts.items()}

    @rx.var
    def has_selected_project(self) -> bool:
        """True when a project is selected."""
        return self.selected_project_id != ""

    @rx.var
    def selected_project(self) -> dict[str, str]:
        """The currently selected project as a UI dict, or empty dict."""
        for p in self._projects:
            if str(p.id) == self.selected_project_id:
                return _project_ui_dict(p)
        return {}

    async def on_load(self) -> None:
        """Load projects from DB."""
        await asyncio.to_thread(init_db, self._db_path)
        self._projects = await asyncio.to_thread(load_all_projects, self._db_path)

    # Explicit setters
    def set_new_name(self, value: str) -> None:
        self.new_name = value

    def set_new_goal(self, value: str) -> None:
        self.new_goal = value

    def set_new_description(self, value: str) -> None:
        self.new_description = value

    def set_new_repo_url(self, value: str) -> None:
        self.new_repo_url = value

    def set_new_owner(self, value: str) -> None:
        self.new_owner = value

    def set_new_triggers(self, value: str) -> None:
        self.new_triggers = value

    def set_status_filter(self, value: str) -> None:
        self.status_filter = value

    def open_create(self) -> None:
        """Open the project creation dialog."""
        self.show_create = True
        self.new_name = ""
        self.new_goal = ""
        self.new_description = ""
        self.new_repo_url = ""
        self.new_owner = ""
        self.new_triggers = ""
        self.create_errors = []

    def close_create(self) -> None:
        """Close the project creation dialog."""
        self.show_create = False

    def deselect_project(self) -> None:
        """Clear the selected project."""
        self.selected_project_id = ""
        self.selected_project_tasks = []

    async def create_project(self) -> None:
        """Validate and save a new project."""
        self.create_errors = []
        data = {
            "name": self.new_name,
            "goal": self.new_goal,
            "status": "active",
        }
        errors = validate_project_data(data)
        if errors:
            self.create_errors = errors
            return

        project = ProjectDefinition(
            name=self.new_name.strip(),
            goal=self.new_goal.strip(),
            description=self.new_description.strip(),
            repo_url=self.new_repo_url.strip(),
            owner=self.new_owner.strip(),
            triggers=self.new_triggers.strip(),
        )

        try:
            await asyncio.to_thread(save_project, project, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to save project")
            self.create_errors.append("Failed to save project.")
            return

        self.show_create = False
        self._projects = await asyncio.to_thread(load_all_projects, self._db_path)

    async def select_project(self, project_id: str) -> None:
        """Select a project and load its tasks."""
        self.selected_project_id = project_id
        try:
            pid = int(project_id)
        except (ValueError, TypeError):
            self.selected_project_tasks = []
            return
        tasks = await asyncio.to_thread(load_tasks_by_project, pid, self._db_path)
        self.selected_project_tasks = [
            {
                "id": str(t.id or 0),
                "title": t.title,
                "status": t.status,
                "priority": t.priority,
                "target": t.target or "(unassigned)",
            }
            for t in tasks
        ]

    async def update_project_status(self, id_and_status: list[str]) -> None:
        """Update a project's status. Receives [project_id, new_status]."""
        project_id = int(id_and_status[0])
        new_status = id_and_status[1]
        if new_status not in VALID_PROJECT_STATUSES:
            return
        try:
            await asyncio.to_thread(update_project, project_id, {"status": new_status}, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to update project status")
            return
        self._projects = await asyncio.to_thread(load_all_projects, self._db_path)
        # Refresh selected project tasks if it's the one being updated
        if self.selected_project_id == str(project_id):
            await self.select_project(self.selected_project_id)

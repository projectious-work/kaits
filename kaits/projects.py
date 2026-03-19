"""Project model — task container with external context and lifecycle (BACK-052).

A project groups related tasks under a shared goal. It carries an optional
external repo reference and has a simple lifecycle (active → paused/completed/archived).
"""

from dataclasses import dataclass
from typing import Any

# Valid project statuses.
# active:    work is ongoing
# paused:    temporarily halted
# completed: goal achieved
# archived:  no longer active; kept for reference
VALID_PROJECT_STATUSES = ("active", "paused", "completed", "archived")


@dataclass
class ProjectDefinition:
    """A project groups related tasks under a shared goal (BACK-052)."""

    # Identity
    name: str  # unique project name
    goal: str  # what the project aims to achieve

    # Description
    description: str = ""  # detailed scope and context

    # External reference
    repo_url: str = ""  # optional repository or external context link

    # Lifecycle
    status: str = "active"  # active, paused, completed, archived

    # Ownership
    owner: str = ""  # agent or human who owns the project

    # Trigger integration (BACK-053: trigger names, comma-separated)
    triggers: str = ""

    # Budget (BACK-061)
    budget_cap_usd: float = 0.0  # 0 = no cap

    # DB identity
    id: int | None = None
    created_at: str = ""
    updated_at: str = ""


def validate_project_data(data: dict[str, Any]) -> list[str]:
    """Validate raw project data dict. Returns a list of error strings (empty = valid)."""
    errors: list[str] = []
    if not data.get("name", "").strip():
        errors.append("Name is required.")
    if not data.get("goal", "").strip():
        errors.append("Goal is required.")
    status = data.get("status", "active")
    if status not in VALID_PROJECT_STATUSES:
        errors.append(f"Invalid status '{status}', must be one of {VALID_PROJECT_STATUSES}")
    return errors


def project_to_db_row(project: ProjectDefinition) -> dict[str, Any]:
    """Convert a ProjectDefinition to a dict suitable for DB insertion."""
    return {
        "name": project.name,
        "goal": project.goal,
        "description": project.description,
        "repo_url": project.repo_url,
        "status": project.status,
        "owner": project.owner,
        "triggers": project.triggers,
        "budget_cap_usd": project.budget_cap_usd,
    }


def project_from_db_row(row: Any) -> ProjectDefinition:
    """Construct a ProjectDefinition from a sqlite3.Row."""
    return ProjectDefinition(
        id=row["id"],
        name=row["name"],
        goal=row["goal"],
        description=row["description"],
        repo_url=row["repo_url"],
        status=row["status"],
        owner=row["owner"],
        triggers=row["triggers"],
        budget_cap_usd=float(dict(row).get("budget_cap_usd", 0.0) or 0.0),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )

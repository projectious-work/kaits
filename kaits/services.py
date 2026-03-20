"""Service layer — thin wrappers over DB functions for both Reflex state and the REST API.

Provides a clean, validated interface for all CRUD operations. Raises ValueError
when validation fails so callers (API routes, state classes) can handle errors uniformly.
"""

import logging
from typing import Any

from kaits.agents import AgentDefinition, validate_agent_data
from kaits.budget import aggregate_costs, cost_by_agent
from kaits.db import (
    delete_agent,
    delete_project,
    delete_task,
    load_agent_by_name,
    load_all_agents_from_db,
    load_all_projects,
    load_all_tasks,
    load_project,
    load_task,
    load_tasks_by_project,
    load_tasks_by_status,
    load_tasks_by_target,
    save_agent,
    save_project,
    save_task,
)
from kaits.db import update_project as db_update_project
from kaits.db import update_task as db_update_task
from kaits.event_log import Event, load_events_by_type, load_events_since, load_recent_events
from kaits.projects import ProjectDefinition, validate_project_data
from kaits.tasks import TaskDefinition, validate_task_data

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------


def list_agents(db_path: str = "kaits.db") -> list[AgentDefinition]:
    """Return all agents from the DB, sorted by name.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        List of AgentDefinition instances, sorted by name.
    """
    agents_dict = load_all_agents_from_db(db_path)
    return list(agents_dict.values())


def get_agent(name: str, db_path: str = "kaits.db") -> AgentDefinition | None:
    """Return a single agent by name, or None if not found.

    Args:
        name: Agent name to look up.
        db_path: Path to the SQLite database file.

    Returns:
        AgentDefinition if found, None otherwise.
    """
    return load_agent_by_name(name, db_path)


def create_agent(data: dict[str, Any], db_path: str = "kaits.db") -> AgentDefinition:
    """Create a new agent from raw data dict, with validation.

    Args:
        data: Raw agent data (must include name, role, goal).
        db_path: Path to the SQLite database file.

    Returns:
        Persisted AgentDefinition with id assigned.

    Raises:
        ValueError: If validation fails; message contains joined error strings.
    """
    errors = validate_agent_data(data)
    if errors:
        raise ValueError("; ".join(errors))

    skills = data.get("skills", [])
    tools = data.get("tools", [])
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]
    if isinstance(tools, str):
        tools = [t.strip() for t in tools.split(",") if t.strip()]

    agent = AgentDefinition(
        name=data["name"],
        role=data["role"],
        goal=data["goal"],
        level=data.get("level", "junior"),
        xp=data.get("xp", 0),
        skills=skills,
        tools=tools,
        autonomy=data.get("autonomy", "supervised"),
        system_prompt=data.get("system_prompt", ""),
        model_provider=data.get("model_provider", "anthropic"),
        model_name=data.get("model_name", "claude-haiku-4-5-20251001"),
        model_base_url=data.get("model_base_url") or None,
        agent_class=data.get("agent_class", "automation"),
        department=data.get("department", ""),
        reports_to=data.get("reports_to", ""),
        traits=data.get("traits", ""),
        dispositions=data.get("dispositions", ""),
        guidelines=data.get("guidelines", ""),
    )
    agent_id = save_agent(agent, db_path)
    agent.id = agent_id
    return agent


def update_agent(name: str, data: dict[str, Any], db_path: str = "kaits.db") -> AgentDefinition:
    """Update an existing agent. Merges data on top of existing agent, then validates.

    Args:
        name: Name of the agent to update.
        data: Fields to update (partial update supported).
        db_path: Path to the SQLite database file.

    Returns:
        Updated AgentDefinition.

    Raises:
        ValueError: If agent not found or validation fails.
    """
    existing = load_agent_by_name(name, db_path)
    if existing is None:
        raise ValueError(f"Agent '{name}' not found.")

    merged: dict[str, Any] = {
        "name": existing.name,
        "role": data.get("role", existing.role),
        "goal": data.get("goal", existing.goal),
        "level": data.get("level", existing.level),
        "xp": data.get("xp", existing.xp),
        "skills": data.get("skills", existing.skills),
        "tools": data.get("tools", existing.tools),
        "autonomy": data.get("autonomy", existing.autonomy),
        "system_prompt": data.get("system_prompt", existing.system_prompt),
        "model_provider": data.get("model_provider", existing.model_provider),
        "model_name": data.get("model_name", existing.model_name),
        "model_base_url": data.get("model_base_url", existing.model_base_url),
        "agent_class": data.get("agent_class", existing.agent_class),
        "department": data.get("department", existing.department),
        "reports_to": data.get("reports_to", existing.reports_to),
        "traits": data.get("traits", existing.traits),
        "dispositions": data.get("dispositions", existing.dispositions),
        "guidelines": data.get("guidelines", existing.guidelines),
    }

    errors = validate_agent_data(merged)
    if errors:
        raise ValueError("; ".join(errors))

    skills = merged["skills"]
    tools = merged["tools"]
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]
    if isinstance(tools, str):
        tools = [t.strip() for t in tools.split(",") if t.strip()]

    updated = AgentDefinition(
        id=existing.id,
        name=merged["name"],
        role=merged["role"],
        goal=merged["goal"],
        level=merged["level"],
        xp=merged["xp"],
        skills=skills,
        tools=tools,
        autonomy=merged["autonomy"],
        system_prompt=merged["system_prompt"],
        model_provider=merged["model_provider"],
        model_name=merged["model_name"],
        model_base_url=merged["model_base_url"] or None,
        agent_class=merged["agent_class"],
        department=merged["department"],
        reports_to=merged["reports_to"],
        traits=merged["traits"],
        dispositions=merged["dispositions"],
        guidelines=merged["guidelines"],
    )
    save_agent(updated, db_path)
    return updated


def remove_agent(name: str, db_path: str = "kaits.db") -> bool:
    """Delete an agent by name.

    Args:
        name: Agent name to delete.
        db_path: Path to the SQLite database file.

    Returns:
        True if the agent was deleted, False if not found.
    """
    return delete_agent(name, db_path)


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------


def list_tasks(
    status: str | None = None,
    target: str | None = None,
    project_id: int | None = None,
    db_path: str = "kaits.db",
) -> list[TaskDefinition]:
    """Return tasks, optionally filtered.

    Args:
        status: Filter by task status (optional).
        target: Filter by target agent name (optional).
        project_id: Filter by project ID (optional).
        db_path: Path to the SQLite database file.

    Returns:
        List of matching TaskDefinition instances.
    """
    if status is not None:
        return load_tasks_by_status(status, db_path)
    if target is not None:
        return load_tasks_by_target(target, db_path)
    if project_id is not None:
        return load_tasks_by_project(project_id, db_path)
    return load_all_tasks(db_path)


def get_task(task_id: int, db_path: str = "kaits.db") -> TaskDefinition | None:
    """Return a task by ID, or None if not found.

    Args:
        task_id: Task primary key.
        db_path: Path to the SQLite database file.

    Returns:
        TaskDefinition if found, None otherwise.
    """
    return load_task(task_id, db_path)


def create_task(data: dict[str, Any], db_path: str = "kaits.db") -> TaskDefinition:
    """Create a new task from raw data dict, with validation.

    Args:
        data: Raw task data (must include title, goal, source).
        db_path: Path to the SQLite database file.

    Returns:
        Persisted TaskDefinition with id assigned.

    Raises:
        ValueError: If validation fails.
    """
    errors = validate_task_data(data)
    if errors:
        raise ValueError("; ".join(errors))

    task = TaskDefinition(
        title=data["title"],
        goal=data["goal"],
        description=data.get("description", ""),
        acceptance_criteria=data.get("acceptance_criteria", ""),
        context=data.get("context", ""),
        source=data.get("source", ""),
        target=data.get("target", ""),
        requires_human_review=bool(data.get("requires_human_review", False)),
        priority=data.get("priority", "medium"),
        status=data.get("status", "draft"),
        triggers=data.get("triggers", ""),
        parent_id=data.get("parent_id"),
        project_id=data.get("project_id"),
    )
    task_id = save_task(task, db_path)
    task.id = task_id
    return task


def update_task(task_id: int, data: dict[str, Any], db_path: str = "kaits.db") -> TaskDefinition | None:
    """Update specific fields on an existing task.

    Args:
        task_id: Task primary key.
        data: Fields to update (partial).
        db_path: Path to the SQLite database file.

    Returns:
        Updated TaskDefinition, or None if not found.

    Raises:
        ValueError: If validation of updated fields fails.
    """
    existing = load_task(task_id, db_path)
    if existing is None:
        return None

    # Validate partial update by merging with existing values
    merged: dict[str, Any] = {
        "title": data.get("title", existing.title),
        "goal": data.get("goal", existing.goal),
        "source": data.get("source", existing.source),
        "status": data.get("status", existing.status),
        "priority": data.get("priority", existing.priority),
    }
    errors = validate_task_data(merged)
    if errors:
        raise ValueError("; ".join(errors))

    db_update_task(task_id, data, db_path)
    return load_task(task_id, db_path)


def remove_task(task_id: int, db_path: str = "kaits.db") -> bool:
    """Delete a task by ID.

    Args:
        task_id: Task primary key.
        db_path: Path to the SQLite database file.

    Returns:
        True if deleted, False if not found.
    """
    return delete_task(task_id, db_path)


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


def list_projects(db_path: str = "kaits.db") -> list[ProjectDefinition]:
    """Return all projects.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        List of ProjectDefinition instances.
    """
    return load_all_projects(db_path)


def get_project(project_id: int, db_path: str = "kaits.db") -> ProjectDefinition | None:
    """Return a project by ID, or None if not found.

    Args:
        project_id: Project primary key.
        db_path: Path to the SQLite database file.

    Returns:
        ProjectDefinition if found, None otherwise.
    """
    return load_project(project_id, db_path)


def create_project(data: dict[str, Any], db_path: str = "kaits.db") -> ProjectDefinition:
    """Create a new project from raw data dict, with validation.

    Args:
        data: Raw project data (must include name and goal).
        db_path: Path to the SQLite database file.

    Returns:
        Persisted ProjectDefinition with id assigned.

    Raises:
        ValueError: If validation fails.
    """
    errors = validate_project_data(data)
    if errors:
        raise ValueError("; ".join(errors))

    project = ProjectDefinition(
        name=data["name"],
        goal=data["goal"],
        description=data.get("description", ""),
        repo_url=data.get("repo_url", ""),
        status=data.get("status", "active"),
        owner=data.get("owner", ""),
        triggers=data.get("triggers", ""),
        budget_cap_usd=float(data.get("budget_cap_usd", 0.0)),
    )
    project_id = save_project(project, db_path)
    project.id = project_id
    return project


def update_project(project_id: int, data: dict[str, Any], db_path: str = "kaits.db") -> ProjectDefinition | None:
    """Update specific fields on an existing project.

    Args:
        project_id: Project primary key.
        data: Fields to update (partial).
        db_path: Path to the SQLite database file.

    Returns:
        Updated ProjectDefinition, or None if not found.

    Raises:
        ValueError: If validation of updated fields fails.
    """
    existing = load_project(project_id, db_path)
    if existing is None:
        return None

    merged: dict[str, Any] = {
        "name": data.get("name", existing.name),
        "goal": data.get("goal", existing.goal),
        "status": data.get("status", existing.status),
    }
    errors = validate_project_data(merged)
    if errors:
        raise ValueError("; ".join(errors))

    db_update_project(project_id, data, db_path)
    return load_project(project_id, db_path)


def remove_project(project_id: int, db_path: str = "kaits.db") -> bool:
    """Delete a project by ID.

    Args:
        project_id: Project primary key.
        db_path: Path to the SQLite database file.

    Returns:
        True if deleted, False if not found.
    """
    return delete_project(project_id, db_path)


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


def list_events(
    since: str | None = None,
    event_type: str | None = None,
    limit: int = 50,
    db_path: str = "kaits.db",
) -> list[Event]:
    """Return events, optionally filtered by timestamp or type.

    Args:
        since: ISO-8601 timestamp; return only events after this point.
        event_type: Filter to a specific event type string.
        limit: Maximum number of events to return (default 50).
        db_path: Path to the SQLite database file.

    Returns:
        List of Event instances.
    """
    if since is not None:
        return load_events_since(since, db_path)
    if event_type is not None:
        return load_events_by_type(event_type, limit, db_path)
    return load_recent_events(limit, db_path)


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


def get_budget_summary(db_path: str = "kaits.db") -> dict[str, Any]:
    """Return aggregated budget summary across all agents.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        Dict with total_usd, call_count, input_tokens, output_tokens, and
        per_agent breakdown.
    """
    totals = aggregate_costs(db_path)
    per_agent = cost_by_agent(db_path)
    return {
        "total_usd": totals["total_usd"],
        "call_count": int(totals["call_count"]),
        "input_tokens": int(totals["input_tokens"]),
        "output_tokens": int(totals["output_tokens"]),
        "per_agent": per_agent,
    }


def get_agent_budget(name: str, db_path: str = "kaits.db") -> dict[str, Any]:
    """Return aggregated cost data for a single agent.

    Args:
        name: Agent name.
        db_path: Path to the SQLite database file.

    Returns:
        Dict with total_usd, call_count, input_tokens, output_tokens for the agent.
    """
    totals = aggregate_costs(db_path, agent_id=name)
    return {
        "agent": name,
        "total_usd": totals["total_usd"],
        "call_count": int(totals["call_count"]),
        "input_tokens": int(totals["input_tokens"]),
        "output_tokens": int(totals["output_tokens"]),
    }


# ---------------------------------------------------------------------------
# Assignment / fit scoring (BACK-077)
# ---------------------------------------------------------------------------


def get_task_candidates(task_id: int, db_path: str = "kaits.db") -> dict[str, Any]:
    """Get agents ranked by fit score for a task.

    Loads the task's requirement_scores (or infers them if empty), then scores
    every agent in the roster via suggest_agents().

    Args:
        task_id: Task primary key.
        db_path: Path to the SQLite database file.

    Returns:
        Dict with keys:
            task_name: str
            requirement_scores: dict[str, float]
            candidates: list of dicts with {name, role, fit_score, capability_scores,
                        thumbnail_points, per_dimension}

    Raises:
        ValueError: If the task is not found.
    """
    from kaits.capabilities import (
        DIMENSIONS,
        CapabilityProfile,
        TaskRequirementProfile,
        infer_task_requirements,
        suggest_agents,
    )
    from kaits.components.radar_chart import radar_polygon_points

    task = load_task(task_id, db_path)
    if task is None:
        raise ValueError(f"Task {task_id} not found.")

    # Build requirement profile — use stored scores if available, else infer
    if task.requirement_scores:
        req_profile = TaskRequirementProfile.from_dict(task.requirement_scores)
    else:
        req_profile = infer_task_requirements(task)

    req_dict = req_profile.to_dict()

    # Fetch agents with their capability profiles
    agents_dict = load_all_agents_from_db(db_path)

    # Score each agent
    scored_pairs = suggest_agents(req_profile, db_path)
    name_to_score = dict(scored_pairs)

    candidates: list[dict[str, Any]] = []
    for agent_name, agent_def in agents_dict.items():
        score = name_to_score.get(agent_name, 0.0)

        # Capability scores from stored profile or defaults
        if agent_def.capability_scores:
            cap_profile = CapabilityProfile.from_dict(agent_def.capability_scores)
        else:
            cap_profile = CapabilityProfile()

        cap_dict = cap_profile.to_dict()

        # Thumbnail polygon points (60px chart)
        thumb_scores = [cap_dict.get(d, 0.5) for d in DIMENSIONS]
        cx = 30.0
        cy = 30.0
        radius = cx - 4.0
        thumb_pts = radar_polygon_points(thumb_scores, cx, cy, radius)

        # Per-dimension breakdown
        per_dim: dict[str, dict[str, float]] = {}
        for dim in DIMENSIONS:
            agent_val = cap_dict.get(dim, 0.5)
            task_val = req_dict.get(dim, 0.0)
            coverage = (min(agent_val, task_val) / task_val) if task_val > 0 else 1.0
            per_dim[dim] = {"agent": round(agent_val, 3), "task": round(task_val, 3), "coverage": round(coverage, 3)}

        candidates.append(
            {
                "name": agent_name,
                "role": agent_def.role,
                "fit_score": round(score, 4),
                "capability_scores": cap_dict,
                "thumbnail_points": thumb_pts,
                "per_dimension": per_dim,
            }
        )

    # Sort by fit_score descending
    candidates.sort(key=lambda c: c["fit_score"], reverse=True)

    return {
        "task_name": task.title,
        "requirement_scores": req_dict,
        "candidates": candidates,
    }


def get_task_agent_fit(task_id: int, agent_name: str, db_path: str = "kaits.db") -> dict[str, Any]:
    """Get detailed fit breakdown for a specific agent-task pair.

    Args:
        task_id: Task primary key.
        agent_name: Agent name to compare.
        db_path: Path to the SQLite database file.

    Returns:
        Dict with keys:
            fit_score: float
            per_dimension: dict mapping dimension → {agent, task, coverage}

    Raises:
        ValueError: If the task or agent is not found.
    """
    from kaits.capabilities import (
        DIMENSIONS,
        CapabilityProfile,
        TaskRequirementProfile,
        fit_score,
        infer_task_requirements,
    )

    task = load_task(task_id, db_path)
    if task is None:
        raise ValueError(f"Task {task_id} not found.")

    agent = load_agent_by_name(agent_name, db_path)
    if agent is None:
        raise ValueError(f"Agent '{agent_name}' not found.")

    # Requirement profile
    if task.requirement_scores:
        req_profile = TaskRequirementProfile.from_dict(task.requirement_scores)
    else:
        req_profile = infer_task_requirements(task)

    # Capability profile
    if agent.capability_scores:
        cap_profile = CapabilityProfile.from_dict(agent.capability_scores)
    else:
        cap_profile = CapabilityProfile()

    score = fit_score(cap_profile, req_profile)
    cap_dict = cap_profile.to_dict()
    req_dict = req_profile.to_dict()

    per_dim: dict[str, dict[str, float]] = {}
    for dim in DIMENSIONS:
        agent_val = cap_dict.get(dim, 0.5)
        task_val = req_dict.get(dim, 0.0)
        coverage = (min(agent_val, task_val) / task_val) if task_val > 0 else 1.0
        per_dim[dim] = {"agent": round(agent_val, 3), "task": round(task_val, 3), "coverage": round(coverage, 3)}

    return {
        "fit_score": round(score, 4),
        "per_dimension": per_dim,
    }

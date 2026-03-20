"""Tests for the kaits service layer (BACK-070)."""

from __future__ import annotations

import pytest

from kaits.db import init_db
from kaits.services import (
    create_agent,
    create_project,
    create_task,
    get_agent,
    get_agent_budget,
    get_budget_summary,
    get_project,
    get_task,
    list_agents,
    list_events,
    list_projects,
    list_tasks,
    remove_agent,
    remove_project,
    remove_task,
    update_agent,
    update_project,
    update_task,
)


@pytest.fixture
def db(tmp_path):
    """Initialise an isolated test database and return its path."""
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------


def test_list_agents_empty(db):
    """list_agents returns an empty list when the DB has no agents."""
    assert list_agents(db) == []


def test_create_and_list_agents(db):
    """create_agent persists an agent and list_agents returns it."""
    data = {"name": "alpha", "role": "Tester", "goal": "Test things.", "source": "human"}
    agent = create_agent(data, db)
    assert agent.id is not None
    assert agent.name == "alpha"

    agents = list_agents(db)
    assert len(agents) == 1
    assert agents[0].name == "alpha"


def test_get_agent_not_found(db):
    """get_agent returns None when the agent does not exist."""
    assert get_agent("ghost", db) is None


def test_get_agent_found(db):
    """get_agent returns the correct agent by name."""
    create_agent({"name": "beta", "role": "Dev", "goal": "Build stuff.", "source": "human"}, db)
    agent = get_agent("beta", db)
    assert agent is not None
    assert agent.name == "beta"


def test_create_agent_validation_error(db):
    """create_agent raises ValueError on missing required fields."""
    with pytest.raises(ValueError, match="Missing required field"):
        create_agent({"name": "bad"}, db)


def test_update_agent(db):
    """update_agent merges changes onto an existing agent."""
    create_agent({"name": "gamma", "role": "QA", "goal": "Quality.", "source": "human"}, db)
    updated = update_agent("gamma", {"role": "Senior QA"}, db)
    assert updated.role == "Senior QA"
    assert updated.goal == "Quality."


def test_update_agent_not_found(db):
    """update_agent raises ValueError when the agent does not exist."""
    with pytest.raises(ValueError, match="not found"):
        update_agent("nobody", {"role": "X"}, db)


def test_remove_agent(db):
    """remove_agent deletes the agent and returns True."""
    create_agent({"name": "delta", "role": "Dev", "goal": "Go.", "source": "human"}, db)
    assert remove_agent("delta", db) is True
    assert get_agent("delta", db) is None


def test_remove_agent_not_found(db):
    """remove_agent returns False when the agent does not exist."""
    assert remove_agent("nobody", db) is False


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------


def test_list_tasks_empty(db):
    """list_tasks returns an empty list when the DB has no tasks."""
    assert list_tasks(db_path=db) == []


def test_create_and_get_task(db):
    """create_task persists a task and get_task retrieves it."""
    data = {"title": "Do something", "goal": "Achieve X.", "source": "human"}
    task = create_task(data, db)
    assert task.id is not None

    fetched = get_task(task.id, db)
    assert fetched is not None
    assert fetched.title == "Do something"


def test_create_task_validation_error(db):
    """create_task raises ValueError on missing required fields."""
    with pytest.raises(ValueError, match="required"):
        create_task({"title": "No goal"}, db)


def test_list_tasks_by_status(db):
    """list_tasks filters by status correctly."""
    create_task({"title": "T1", "goal": "G1", "source": "human", "status": "draft"}, db)
    create_task({"title": "T2", "goal": "G2", "source": "human", "status": "ready"}, db)

    drafts = list_tasks(status="draft", db_path=db)
    assert all(t.status == "draft" for t in drafts)
    assert len(drafts) == 1


def test_update_task(db):
    """update_task applies partial changes to a task."""
    task = create_task({"title": "Original", "goal": "G.", "source": "human"}, db)
    updated = update_task(task.id, {"title": "Updated"}, db)
    assert updated is not None
    assert updated.title == "Updated"
    assert updated.goal == "G."


def test_update_task_not_found(db):
    """update_task returns None when the task does not exist."""
    result = update_task(9999, {"title": "X"}, db)
    assert result is None


def test_remove_task(db):
    """remove_task deletes the task and returns True."""
    task = create_task({"title": "Temp", "goal": "G.", "source": "human"}, db)
    assert remove_task(task.id, db) is True
    assert get_task(task.id, db) is None


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


def test_create_and_list_projects(db):
    """create_project and list_projects work end-to-end."""
    create_project({"name": "alpha-proj", "goal": "Ship it."}, db)
    projects = list_projects(db)
    assert len(projects) == 1
    assert projects[0].name == "alpha-proj"


def test_get_project_not_found(db):
    """get_project returns None for an unknown ID."""
    assert get_project(9999, db) is None


def test_update_project(db):
    """update_project merges changes onto an existing project."""
    proj = create_project({"name": "proj-x", "goal": "X."}, db)
    updated = update_project(proj.id, {"goal": "Updated goal."}, db)
    assert updated is not None
    assert updated.goal == "Updated goal."


def test_remove_project(db):
    """remove_project deletes the project and returns True."""
    proj = create_project({"name": "proj-y", "goal": "Y."}, db)
    assert remove_project(proj.id, db) is True
    assert get_project(proj.id, db) is None


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


def test_list_events_empty(db):
    """list_events returns an empty list when there are no events."""
    events = list_events(db_path=db)
    assert isinstance(events, list)


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


def test_get_budget_summary(db):
    """get_budget_summary returns a dict with expected keys."""
    summary = get_budget_summary(db)
    assert "total_usd" in summary
    assert "call_count" in summary
    assert "per_agent" in summary


def test_get_agent_budget(db):
    """get_agent_budget returns a dict with expected keys."""
    data = get_agent_budget("some-agent", db)
    assert data["agent"] == "some-agent"
    assert "total_usd" in data
    assert "call_count" in data

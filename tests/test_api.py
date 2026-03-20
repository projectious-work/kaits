"""Integration tests for the kaits REST API (BACK-070).

Uses httpx.AsyncClient with ASGITransport for in-process HTTP testing.
"""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from kaits.api import create_api_app
from kaits.db import init_db


@pytest.fixture
async def api_client(tmp_path):
    """Create an isolated API client backed by a temp DB."""
    db_path = str(tmp_path / "test.db")
    init_db(db_path)
    app = create_api_app(db_path)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------


async def test_list_agents_empty(api_client):
    """GET /api/agents returns an empty list when no agents exist."""
    resp = await api_client.get("/api/agents")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_create_agent(api_client):
    """POST /api/agents creates an agent and returns 201."""
    payload = {"name": "alpha", "role": "Dev", "goal": "Build things."}
    resp = await api_client.post("/api/agents", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "alpha"
    assert data["role"] == "Dev"
    assert data["id"] is not None


async def test_get_agent(api_client):
    """GET /api/agents/{name} returns the agent after creation."""
    await api_client.post("/api/agents", json={"name": "beta", "role": "QA", "goal": "Test."})
    resp = await api_client.get("/api/agents/beta")
    assert resp.status_code == 200
    assert resp.json()["name"] == "beta"


async def test_get_agent_not_found(api_client):
    """GET /api/agents/{name} returns 404 when agent does not exist."""
    resp = await api_client.get("/api/agents/ghost")
    assert resp.status_code == 404


async def test_create_agent_validation_error(api_client):
    """POST /api/agents with missing fields returns 422."""
    resp = await api_client.post("/api/agents", json={"name": "bad"})
    assert resp.status_code == 422


async def test_update_agent(api_client):
    """PUT /api/agents/{name} updates the agent."""
    await api_client.post("/api/agents", json={"name": "gamma", "role": "Junior", "goal": "Learn."})
    resp = await api_client.put("/api/agents/gamma", json={"role": "Senior"})
    assert resp.status_code == 200
    assert resp.json()["role"] == "Senior"


async def test_update_agent_not_found(api_client):
    """PUT /api/agents/{name} returns 404 when agent does not exist."""
    resp = await api_client.put("/api/agents/nobody", json={"role": "X"})
    assert resp.status_code == 404


async def test_delete_agent(api_client):
    """DELETE /api/agents/{name} removes the agent and returns 204."""
    await api_client.post("/api/agents", json={"name": "delta", "role": "Dev", "goal": "Go."})
    resp = await api_client.delete("/api/agents/delta")
    assert resp.status_code == 204
    # Confirm it is gone
    assert (await api_client.get("/api/agents/delta")).status_code == 404


async def test_delete_agent_not_found(api_client):
    """DELETE /api/agents/{name} returns 404 when agent does not exist."""
    resp = await api_client.delete("/api/agents/ghost")
    assert resp.status_code == 404


async def test_list_agents_after_create(api_client):
    """GET /api/agents returns all created agents."""
    for name in ("a1", "a2", "a3"):
        await api_client.post("/api/agents", json={"name": name, "role": "R", "goal": "G."})
    resp = await api_client.get("/api/agents")
    names = [a["name"] for a in resp.json()]
    assert set(names) == {"a1", "a2", "a3"}


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------


async def test_list_tasks_empty(api_client):
    """GET /api/tasks returns an empty list initially."""
    resp = await api_client.get("/api/tasks")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_create_task(api_client):
    """POST /api/tasks creates a task and returns 201."""
    payload = {"title": "First task", "goal": "Do X.", "source": "human"}
    resp = await api_client.post("/api/tasks", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "First task"
    assert data["id"] is not None


async def test_get_task(api_client):
    """GET /api/tasks/{id} returns the task after creation."""
    resp = await api_client.post("/api/tasks", json={"title": "T", "goal": "G.", "source": "human"})
    task_id = resp.json()["id"]
    resp2 = await api_client.get(f"/api/tasks/{task_id}")
    assert resp2.status_code == 200
    assert resp2.json()["id"] == task_id


async def test_get_task_not_found(api_client):
    """GET /api/tasks/{id} returns 404 when task does not exist."""
    resp = await api_client.get("/api/tasks/9999")
    assert resp.status_code == 404


async def test_create_task_validation_error(api_client):
    """POST /api/tasks with missing fields returns 422."""
    resp = await api_client.post("/api/tasks", json={"title": "No goal"})
    assert resp.status_code == 422


async def test_update_task(api_client):
    """PUT /api/tasks/{id} updates the task."""
    resp = await api_client.post("/api/tasks", json={"title": "Old", "goal": "G.", "source": "human"})
    task_id = resp.json()["id"]
    resp2 = await api_client.put(f"/api/tasks/{task_id}", json={"title": "New"})
    assert resp2.status_code == 200
    assert resp2.json()["title"] == "New"


async def test_update_task_not_found(api_client):
    """PUT /api/tasks/{id} returns 404 when task does not exist."""
    resp = await api_client.put("/api/tasks/9999", json={"title": "X"})
    assert resp.status_code == 404


async def test_delete_task(api_client):
    """DELETE /api/tasks/{id} removes the task and returns 204."""
    resp = await api_client.post("/api/tasks", json={"title": "Temp", "goal": "G.", "source": "human"})
    task_id = resp.json()["id"]
    resp2 = await api_client.delete(f"/api/tasks/{task_id}")
    assert resp2.status_code == 204
    assert (await api_client.get(f"/api/tasks/{task_id}")).status_code == 404


async def test_delete_task_not_found(api_client):
    """DELETE /api/tasks/{id} returns 404 when task does not exist."""
    resp = await api_client.delete("/api/tasks/9999")
    assert resp.status_code == 404


async def test_list_tasks_filter_by_status(api_client):
    """GET /api/tasks?status=draft returns only draft tasks."""
    await api_client.post("/api/tasks", json={"title": "T1", "goal": "G.", "source": "human", "status": "draft"})
    await api_client.post("/api/tasks", json={"title": "T2", "goal": "G.", "source": "human", "status": "ready"})
    resp = await api_client.get("/api/tasks?status=draft")
    assert resp.status_code == 200
    tasks = resp.json()
    assert all(t["status"] == "draft" for t in tasks)
    assert len(tasks) == 1


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


async def test_list_projects_empty(api_client):
    """GET /api/projects returns empty list initially."""
    resp = await api_client.get("/api/projects")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_create_project(api_client):
    """POST /api/projects creates a project and returns 201."""
    resp = await api_client.post("/api/projects", json={"name": "proj-a", "goal": "Ship it."})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "proj-a"
    assert data["id"] is not None


async def test_get_project(api_client):
    """GET /api/projects/{id} returns the project after creation."""
    resp = await api_client.post("/api/projects", json={"name": "proj-b", "goal": "Build."})
    proj_id = resp.json()["id"]
    resp2 = await api_client.get(f"/api/projects/{proj_id}")
    assert resp2.status_code == 200
    assert resp2.json()["id"] == proj_id


async def test_get_project_not_found(api_client):
    """GET /api/projects/{id} returns 404 when project does not exist."""
    resp = await api_client.get("/api/projects/9999")
    assert resp.status_code == 404


async def test_update_project(api_client):
    """PUT /api/projects/{id} updates the project."""
    resp = await api_client.post("/api/projects", json={"name": "proj-c", "goal": "Original."})
    proj_id = resp.json()["id"]
    resp2 = await api_client.put(f"/api/projects/{proj_id}", json={"goal": "Updated."})
    assert resp2.status_code == 200
    assert resp2.json()["goal"] == "Updated."


async def test_delete_project(api_client):
    """DELETE /api/projects/{id} removes the project and returns 204."""
    resp = await api_client.post("/api/projects", json={"name": "proj-d", "goal": "Temp."})
    proj_id = resp.json()["id"]
    resp2 = await api_client.delete(f"/api/projects/{proj_id}")
    assert resp2.status_code == 204
    assert (await api_client.get(f"/api/projects/{proj_id}")).status_code == 404


async def test_delete_project_not_found(api_client):
    """DELETE /api/projects/{id} returns 404 when project does not exist."""
    resp = await api_client.delete("/api/projects/9999")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


async def test_list_events_empty(api_client):
    """GET /api/events returns an empty list initially."""
    resp = await api_client.get("/api/events")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


async def test_budget_summary(api_client):
    """GET /api/budget/summary returns the expected keys."""
    resp = await api_client.get("/api/budget/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_usd" in data
    assert "call_count" in data
    assert "per_agent" in data


async def test_agent_budget(api_client):
    """GET /api/budget/agent/{name} returns per-agent budget data."""
    resp = await api_client.get("/api/budget/agent/some-agent")
    assert resp.status_code == 200
    data = resp.json()
    assert data["agent"] == "some-agent"
    assert "total_usd" in data

"""Tests for BACK-077: Task-Agent Fit Overlay — assignment service, API endpoints,
and AssignmentState.

Patterns followed:
- Service tests use tmp_path for isolated SQLite DBs.
- API tests use httpx.AsyncClient with ASGITransport (see test_api.py).
- State tests use AssignmentState() with no args (type: ignore[call-arg]),
  following the TaskState test pattern in test_task_state.py.
"""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from kaits.agents import AgentDefinition
from kaits.api import create_api_app
from kaits.db import init_db, save_agent, save_task
from kaits.services import get_task_agent_fit, get_task_candidates
from kaits.state.assignment import AssignmentState
from kaits.tasks import TaskDefinition

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_agent(name: str = "agent-a", role: str = "Developer", cap: dict | None = None) -> AgentDefinition:
    cap_scores = cap or {"quality": 0.9, "speed": 0.7, "reliability": 0.8, "breadth": 0.6, "efficiency": 0.7}
    a = AgentDefinition(name=name, role=role, goal="Do work.")
    a.capability_scores = cap_scores
    return a


def _make_task(
    title: str = "Implement feature",
    req: dict | None = None,
) -> TaskDefinition:
    req_scores = req or {"quality": 0.8, "speed": 0.5, "reliability": 0.7, "breadth": 0.4, "efficiency": 0.5}
    t = TaskDefinition(title=title, goal="Done.", source="human")
    t.requirement_scores = req_scores
    return t


def _setup_db(tmp_path, agents=None, tasks=None):
    """Initialise a temp DB with optional agents and tasks. Returns (db_path, task_ids)."""
    db_path = str(tmp_path / "test.db")
    init_db(db_path)

    if agents:
        for a in agents:
            save_agent(a, db_path)

    task_ids = []
    if tasks:
        for t in tasks:
            tid = save_task(t, db_path)
            task_ids.append(tid)

    return db_path, task_ids


# ---------------------------------------------------------------------------
# Service: get_task_candidates
# ---------------------------------------------------------------------------


def test_candidates_returns_ranked_list(tmp_path):
    """get_task_candidates returns agents sorted by fit score descending."""
    high = {"quality": 0.9, "speed": 0.9, "reliability": 0.9, "breadth": 0.9, "efficiency": 0.9}
    low = {"quality": 0.1, "speed": 0.1, "reliability": 0.1, "breadth": 0.1, "efficiency": 0.1}
    agent_good = _make_agent("good-agent", cap=high)
    agent_poor = _make_agent("poor-agent", cap=low)
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[agent_good, agent_poor], tasks=[task])

    result = get_task_candidates(task_ids[0], db_path)
    candidates = result["candidates"]

    assert len(candidates) == 2
    # Best fit first
    assert candidates[0]["name"] == "good-agent"
    assert candidates[0]["fit_score"] > candidates[1]["fit_score"]


def test_candidates_result_structure(tmp_path):
    """get_task_candidates result has the expected top-level keys."""
    task = _make_task(title="Structured task")
    db_path, task_ids = _setup_db(tmp_path, agents=[_make_agent()], tasks=[task])

    result = get_task_candidates(task_ids[0], db_path)

    assert "task_name" in result
    assert result["task_name"] == "Structured task"
    assert "requirement_scores" in result
    assert "candidates" in result


def test_candidates_per_dimension_breakdown(tmp_path):
    """Each candidate entry contains per_dimension with agent, task, coverage keys."""
    from kaits.capabilities import DIMENSIONS

    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[_make_agent()], tasks=[task])

    result = get_task_candidates(task_ids[0], db_path)
    candidate = result["candidates"][0]

    assert "per_dimension" in candidate
    for dim in DIMENSIONS:
        assert dim in candidate["per_dimension"]
        dim_data = candidate["per_dimension"][dim]
        assert "agent" in dim_data
        assert "task" in dim_data
        assert "coverage" in dim_data


def test_candidates_thumbnail_points_present(tmp_path):
    """Each candidate entry includes thumbnail_points for the SVG polygon."""
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[_make_agent()], tasks=[task])

    result = get_task_candidates(task_ids[0], db_path)
    candidate = result["candidates"][0]

    assert "thumbnail_points" in candidate
    # Should be a non-empty string of space-separated "x,y" pairs
    assert len(candidate["thumbnail_points"]) > 0


def test_candidates_empty_roster(tmp_path):
    """get_task_candidates with no agents returns an empty candidates list."""
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, tasks=[task])

    result = get_task_candidates(task_ids[0], db_path)
    assert result["candidates"] == []


def test_candidates_no_requirements_all_equal(tmp_path):
    """Task with no requirement scores: inferred requirements are used; agents still ranked."""
    task_no_req = TaskDefinition(title="Free task", goal="Do anything.", source="human")
    # requirement_scores intentionally empty — will trigger infer_task_requirements
    agent_a = _make_agent("alpha")
    low_cap = {"quality": 0.3, "speed": 0.3, "reliability": 0.3, "breadth": 0.3, "efficiency": 0.3}
    agent_b = _make_agent("beta", cap=low_cap)
    db_path, task_ids = _setup_db(tmp_path, agents=[agent_a, agent_b], tasks=[task_no_req])

    result = get_task_candidates(task_ids[0], db_path)
    # Should not raise; both candidates returned
    assert len(result["candidates"]) == 2


def test_candidates_task_not_found_raises(tmp_path):
    """get_task_candidates raises ValueError for a nonexistent task ID."""
    db_path, _ = _setup_db(tmp_path)

    with pytest.raises(ValueError, match="not found"):
        get_task_candidates(9999, db_path)


def test_candidates_agent_with_no_scores_defaults(tmp_path):
    """An agent with empty capability_scores uses CapabilityProfile defaults (0.5)."""
    agent = AgentDefinition(name="empty-agent", role="Tester", goal="Test.")
    # capability_scores left as empty dict — service should default to 0.5 on all dims
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    result = get_task_candidates(task_ids[0], db_path)
    assert len(result["candidates"]) == 1
    # All capability values should default to 0.5
    cap = result["candidates"][0]["capability_scores"]
    for v in cap.values():
        assert abs(v - 0.5) < 0.01


# ---------------------------------------------------------------------------
# Service: get_task_agent_fit
# ---------------------------------------------------------------------------


def test_fit_breakdown_structure(tmp_path):
    """get_task_agent_fit returns fit_score and per_dimension keys."""
    from kaits.capabilities import DIMENSIONS

    agent = _make_agent()
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    result = get_task_agent_fit(task_ids[0], "agent-a", db_path)

    assert "fit_score" in result
    assert 0.0 <= result["fit_score"] <= 1.0
    assert "per_dimension" in result
    for dim in DIMENSIONS:
        assert dim in result["per_dimension"]


def test_fit_high_capability_yields_high_score(tmp_path):
    """An agent whose capabilities exceed requirements scores >= 0.9."""
    agent = _make_agent(cap={"quality": 1.0, "speed": 1.0, "reliability": 1.0, "breadth": 1.0, "efficiency": 1.0})
    task = _make_task(req={"quality": 0.5, "speed": 0.5, "reliability": 0.5, "breadth": 0.5, "efficiency": 0.5})
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    result = get_task_agent_fit(task_ids[0], "agent-a", db_path)
    assert result["fit_score"] >= 0.99


def test_fit_low_capability_yields_low_score(tmp_path):
    """An agent with zero capabilities scores 0.0."""
    agent = _make_agent(cap={"quality": 0.0, "speed": 0.0, "reliability": 0.0, "breadth": 0.0, "efficiency": 0.0})
    task = _make_task(req={"quality": 0.8, "speed": 0.8, "reliability": 0.8, "breadth": 0.8, "efficiency": 0.8})
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    result = get_task_agent_fit(task_ids[0], "agent-a", db_path)
    assert result["fit_score"] == 0.0


def test_fit_task_not_found_raises(tmp_path):
    """get_task_agent_fit raises ValueError for a nonexistent task."""
    agent = _make_agent()
    db_path, _ = _setup_db(tmp_path, agents=[agent])

    with pytest.raises(ValueError, match="not found"):
        get_task_agent_fit(9999, "agent-a", db_path)


def test_fit_agent_not_found_raises(tmp_path):
    """get_task_agent_fit raises ValueError for a nonexistent agent."""
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, tasks=[task])

    with pytest.raises(ValueError, match="not found"):
        get_task_agent_fit(task_ids[0], "ghost-agent", db_path)


def test_fit_coverage_per_dimension(tmp_path):
    """Per-dimension coverage is min(agent, task) / task, clamped to [0,1]."""
    agent = _make_agent(cap={"quality": 0.6, "speed": 0.5, "reliability": 0.8, "breadth": 0.5, "efficiency": 0.5})
    task = _make_task(req={"quality": 0.8, "speed": 0.5, "reliability": 0.8, "breadth": 0.5, "efficiency": 0.5})
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    result = get_task_agent_fit(task_ids[0], "agent-a", db_path)
    per_dim = result["per_dimension"]
    # Quality: 0.6 / 0.8 = 0.75
    assert abs(per_dim["quality"]["coverage"] - 0.75) < 0.01
    # Speed: min(0.5, 0.5) / 0.5 = 1.0
    assert abs(per_dim["speed"]["coverage"] - 1.0) < 0.01


# ---------------------------------------------------------------------------
# API: /tasks/{id}/candidates
# ---------------------------------------------------------------------------


@pytest.fixture
async def api_client_with_data(tmp_path):
    """API client with one task and two agents seeded in the DB."""
    db_path = str(tmp_path / "test.db")
    init_db(db_path)

    top_cap = {"quality": 0.9, "speed": 0.9, "reliability": 0.9, "breadth": 0.9, "efficiency": 0.9}
    bot_cap = {"quality": 0.1, "speed": 0.1, "reliability": 0.1, "breadth": 0.1, "efficiency": 0.1}
    agent_good = _make_agent("top-agent", cap=top_cap)
    agent_poor = _make_agent("low-agent", cap=bot_cap)
    save_agent(agent_good, db_path)
    save_agent(agent_poor, db_path)

    task = _make_task()
    task_id = save_task(task, db_path)

    app = create_api_app(db_path)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, task_id


async def test_api_candidates_returns_200(api_client_with_data):
    """GET /api/tasks/{id}/candidates returns 200 with candidates list."""
    client, task_id = api_client_with_data
    resp = await client.get(f"/api/tasks/{task_id}/candidates")
    assert resp.status_code == 200
    data = resp.json()
    assert "candidates" in data
    assert len(data["candidates"]) == 2


async def test_api_candidates_ranked_descending(api_client_with_data):
    """Candidates are sorted by fit_score descending in API response."""
    client, task_id = api_client_with_data
    resp = await client.get(f"/api/tasks/{task_id}/candidates")
    candidates = resp.json()["candidates"]
    scores = [c["fit_score"] for c in candidates]
    assert scores == sorted(scores, reverse=True)


async def test_api_candidates_404_missing_task(tmp_path):
    """GET /api/tasks/9999/candidates returns 404 when task does not exist."""
    db_path = str(tmp_path / "empty.db")
    init_db(db_path)
    app = create_api_app(db_path)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/tasks/9999/candidates")
    assert resp.status_code == 404


async def test_api_candidates_has_task_name(api_client_with_data):
    """Candidates response includes task_name field."""
    client, task_id = api_client_with_data
    resp = await client.get(f"/api/tasks/{task_id}/candidates")
    assert "task_name" in resp.json()
    assert resp.json()["task_name"] == "Implement feature"


# ---------------------------------------------------------------------------
# API: /tasks/{id}/fit/{agent_name}
# ---------------------------------------------------------------------------


async def test_api_fit_returns_200(api_client_with_data):
    """GET /api/tasks/{id}/fit/{name} returns 200 with fit_score and per_dimension."""
    client, task_id = api_client_with_data
    resp = await client.get(f"/api/tasks/{task_id}/fit/top-agent")
    assert resp.status_code == 200
    data = resp.json()
    assert "fit_score" in data
    assert "per_dimension" in data


async def test_api_fit_404_missing_task(tmp_path):
    """GET /api/tasks/9999/fit/x returns 404 when task does not exist."""
    db_path = str(tmp_path / "empty.db")
    init_db(db_path)
    app = create_api_app(db_path)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/tasks/9999/fit/x")
    assert resp.status_code == 404


async def test_api_fit_404_missing_agent(api_client_with_data):
    """GET /api/tasks/{id}/fit/ghost returns 404 when agent does not exist."""
    client, task_id = api_client_with_data
    resp = await client.get(f"/api/tasks/{task_id}/fit/ghost-agent")
    assert resp.status_code == 404


async def test_api_fit_per_dimension_has_all_dimensions(api_client_with_data):
    """Fit breakdown includes all five capability dimensions."""
    from kaits.capabilities import DIMENSIONS

    client, task_id = api_client_with_data
    resp = await client.get(f"/api/tasks/{task_id}/fit/top-agent")
    per_dim = resp.json()["per_dimension"]
    for dim in DIMENSIONS:
        assert dim in per_dim


# ---------------------------------------------------------------------------
# AssignmentState
# ---------------------------------------------------------------------------


async def test_assignment_state_select_task_loads_candidates(tmp_path):
    """select_task_for_assignment sets has_task_selected and populates candidates."""
    agent = _make_agent()
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    state = AssignmentState()  # type: ignore[call-arg]
    state._db_path = db_path

    await state.select_task_for_assignment(str(task_ids[0]))

    assert state._selected_task_id == task_ids[0]
    assert state._selected_task_name == "Implement feature"
    assert len(state._candidates) == 1


async def test_assignment_state_select_candidate(tmp_path):
    """select_candidate sets overlay_agent_name."""
    agent = _make_agent()
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    state = AssignmentState()  # type: ignore[call-arg]
    state._db_path = db_path

    await state.select_task_for_assignment(str(task_ids[0]))
    state.select_candidate("agent-a")

    assert state._overlay_agent_name == "agent-a"


async def test_assignment_state_clear_assignment(tmp_path):
    """clear_assignment resets all state to defaults."""
    agent = _make_agent()
    task = _make_task()
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    state = AssignmentState()  # type: ignore[call-arg]
    state._db_path = db_path

    await state.select_task_for_assignment(str(task_ids[0]))
    state.select_candidate("agent-a")
    state.clear_assignment()

    assert state._selected_task_id == 0
    assert state._candidates == []
    assert state._overlay_agent_name == ""
    assert not state.has_task_selected


async def test_assignment_state_has_task_selected_false_initially():
    """has_task_selected is False before any task is selected."""
    state = AssignmentState()  # type: ignore[call-arg]
    assert not state.has_task_selected


async def test_assignment_state_overlay_candidate_empty_when_no_selection():
    """overlay_candidate returns empty dict when no candidate is selected."""
    state = AssignmentState()  # type: ignore[call-arg]
    assert state.overlay_candidate == {}


async def test_assignment_state_overlay_fit_pct(tmp_path):
    """overlay_fit_pct returns a percentage string like '87%'."""
    agent = _make_agent(cap={"quality": 0.9, "speed": 0.9, "reliability": 0.9, "breadth": 0.9, "efficiency": 0.9})
    task = _make_task(req={"quality": 0.8, "speed": 0.8, "reliability": 0.8, "breadth": 0.8, "efficiency": 0.8})
    db_path, task_ids = _setup_db(tmp_path, agents=[agent], tasks=[task])

    state = AssignmentState()  # type: ignore[call-arg]
    state._db_path = db_path

    await state.select_task_for_assignment(str(task_ids[0]))
    state.select_candidate("agent-a")

    pct = state.overlay_fit_pct
    assert pct.endswith("%")
    assert int(pct[:-1]) == 100  # all caps exceed requirements → 100%


async def test_assignment_state_task_not_found_resets(tmp_path):
    """select_task_for_assignment with invalid task_id resets state gracefully."""
    db_path, _ = _setup_db(tmp_path)
    state = AssignmentState()  # type: ignore[call-arg]
    state._db_path = db_path
    state._selected_task_id = 5  # set something

    await state.select_task_for_assignment("9999")

    assert state._selected_task_id == 0
    assert not state.has_task_selected

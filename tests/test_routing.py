"""Tests for department routing and escalation (BACK-054)."""

from __future__ import annotations

from kaits.agents import AgentDefinition
from kaits.routing import (
    create_escalation_task,
    get_department_agents,
    get_department_head,
    resolve_task_target,
)
from kaits.tasks import TaskDefinition


def _agent(**kw) -> AgentDefinition:
    defaults = {"name": "dev-1", "role": "Engineer", "goal": "Build"}
    defaults.update(kw)
    return AgentDefinition(**defaults)


def _task(**kw) -> TaskDefinition:
    defaults = {"title": "Test", "goal": "G", "source": "human"}
    defaults.update(kw)
    return TaskDefinition(**defaults)


def _agents(*items: AgentDefinition) -> dict[str, AgentDefinition]:
    return {a.name: a for a in items}


# ---------------------------------------------------------------------------
# get_department_agents
# ---------------------------------------------------------------------------


class TestGetDepartmentAgents:
    def test_empty_agents(self):
        assert get_department_agents("engineering", {}) == []

    def test_filters_by_department(self):
        agents = _agents(
            _agent(name="dev-1", department="engineering"),
            _agent(name="dev-2", department="engineering"),
            _agent(name="pm-1", department="product"),
        )
        result = get_department_agents("engineering", agents)
        assert len(result) == 2
        assert {a.name for a in result} == {"dev-1", "dev-2"}

    def test_case_insensitive(self):
        agents = _agents(_agent(name="dev-1", department="Engineering"))
        result = get_department_agents("engineering", agents)
        assert len(result) == 1

    def test_no_match(self):
        agents = _agents(_agent(name="dev-1", department="engineering"))
        assert get_department_agents("marketing", agents) == []

    def test_sorted_by_name(self):
        agents = _agents(
            _agent(name="zeta", department="eng"),
            _agent(name="alpha", department="eng"),
        )
        result = get_department_agents("eng", agents)
        assert [a.name for a in result] == ["alpha", "zeta"]


# ---------------------------------------------------------------------------
# get_department_head
# ---------------------------------------------------------------------------


class TestGetDepartmentHead:
    def test_no_agents(self):
        assert get_department_head("engineering", {}) is None

    def test_single_agent_no_reports_to(self):
        agents = _agents(_agent(name="lead", department="eng"))
        head = get_department_head("eng", agents)
        assert head is not None
        assert head.name == "lead"

    def test_prefers_no_reports_to(self):
        agents = _agents(
            _agent(name="junior", department="eng", reports_to="lead"),
            _agent(name="lead", department="eng", reports_to=""),
        )
        head = get_department_head("eng", agents)
        assert head is not None
        assert head.name == "lead"

    def test_all_have_manager_falls_back_alpha(self):
        agents = _agents(
            _agent(name="charlie", department="eng", reports_to="cto"),
            _agent(name="alpha", department="eng", reports_to="cto"),
        )
        head = get_department_head("eng", agents)
        assert head is not None
        assert head.name == "alpha"


# ---------------------------------------------------------------------------
# resolve_task_target
# ---------------------------------------------------------------------------


class TestResolveTaskTarget:
    def test_empty_target(self):
        assert resolve_task_target("", {}) == ""

    def test_direct_agent_match(self):
        agents = _agents(_agent(name="dev-1"))
        assert resolve_task_target("dev-1", agents) == "dev-1"

    def test_department_resolves_to_head(self):
        agents = _agents(
            _agent(name="lead", department="engineering", reports_to=""),
            _agent(name="junior", department="engineering", reports_to="lead"),
        )
        assert resolve_task_target("engineering", agents) == "lead"

    def test_unknown_target_returned_as_is(self):
        agents = _agents(_agent(name="dev-1"))
        assert resolve_task_target("nonexistent", agents) == "nonexistent"

    def test_agent_name_takes_precedence(self):
        # Agent named "engineering" should be matched by name, not as department
        agents = _agents(
            _agent(name="engineering", department="ops"),
            _agent(name="dev-1", department="engineering"),
        )
        assert resolve_task_target("engineering", agents) == "engineering"


# ---------------------------------------------------------------------------
# create_escalation_task
# ---------------------------------------------------------------------------


class TestCreateEscalationTask:
    def test_creates_task_for_manager(self):
        agents = _agents(
            _agent(name="dev-1", department="eng", reports_to="cto"),
            _agent(name="cto", department="exec"),
        )
        task = _task(title="Broken build", goal="Fix CI", status="failed", target="dev-1")
        agent = agents["dev-1"]
        result = create_escalation_task(task, agent, agents)
        assert result is not None
        assert result.target == "cto"
        assert result.source == "dev-1"
        assert result.priority == "high"
        assert result.status == "ready"
        assert "Broken build" in result.title
        assert "Fix CI" in result.goal

    def test_returns_none_no_reports_to(self):
        agents = _agents(_agent(name="dev-1", department="eng"))
        task = _task(status="paused", target="dev-1")
        result = create_escalation_task(task, agents["dev-1"], agents)
        assert result is None

    def test_returns_none_self_reports(self):
        agents = _agents(_agent(name="dev-1", reports_to="dev-1"))
        task = _task(status="failed", target="dev-1")
        result = create_escalation_task(task, agents["dev-1"], agents)
        assert result is None

    def test_returns_none_manager_not_in_dict(self):
        agents = _agents(_agent(name="dev-1", reports_to="unknown-cto"))
        task = _task(status="failed", target="dev-1")
        result = create_escalation_task(task, agents["dev-1"], agents)
        assert result is None

"""Tests for the unified task panel — event log wiring, detail panel, auto-review (BACK-048)."""

from __future__ import annotations

from kaits.agents import AgentDefinition
from kaits.db import init_db, save_agent, save_task
from kaits.event_log import load_events_by_task
from kaits.state.tasks import TaskState, _task_ui_dict
from kaits.tasks import TaskDefinition


def _make_state(db_path: str) -> TaskState:
    state = TaskState()  # type: ignore[call-arg]
    state._db_path = db_path
    return state


async def _drain(gen: object) -> None:
    """Drain an async generator (Reflex event handler that yields)."""
    if hasattr(gen, "__anext__"):
        async for _ in gen:
            pass
    else:
        await gen


def _t(**kw) -> TaskDefinition:
    defaults = {"title": "Test", "goal": "G", "source": "human"}
    defaults.update(kw)
    return TaskDefinition(**defaults)


def _make_agent(name: str, agent_class: str = "automation") -> AgentDefinition:
    return AgentDefinition(
        name=name,
        role="tester",
        goal="test things",
        agent_class=agent_class,
    )


class TestTaskUiDict:
    def test_includes_acceptance_criteria_and_context(self):
        task = _t(acceptance_criteria="AC text", context="CTX text")
        d = _task_ui_dict(task)
        assert d["acceptance_criteria"] == "AC text"
        assert d["context"] == "CTX text"

    def test_includes_all_expected_keys(self):
        d = _task_ui_dict(_t())
        expected = {
            "id",
            "title",
            "goal",
            "description",
            "acceptance_criteria",
            "context",
            "source",
            "target",
            "requires_human_review",
            "priority",
            "status",
            "triggers",
            "project_id",
            "parent_id",
            "created_at",
        }
        assert set(d.keys()) == expected


class TestEventLogWiring:
    async def test_create_task_fires_event(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())

        state.new_title = "Evented task"
        state.new_goal = "Test event firing"
        await _drain(state.create_task())

        assert len(state._tasks) == 1
        task_id = state._tasks[0].id
        events = load_events_by_task(task_id, db)
        assert len(events) == 1
        assert events[0].event_type == "task_created"
        assert events[0].source == "human"
        assert events[0].payload["title"] == "Evented task"

    async def test_update_status_fires_event(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        tid = save_task(_t(), db)
        state = _make_state(db)
        await _drain(state.on_load())

        await _drain(state.update_status([str(tid), "executing"]))

        events = load_events_by_task(tid, db)
        assert len(events) == 1
        assert events[0].event_type == "task_updated"
        assert events[0].payload["status"] == "executing"


class TestAutoReviewFlag:
    async def test_subscription_agent_auto_sets_review(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_make_agent("sub-agent", "subscription"), db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.new_title = "Sub task"
        state.new_goal = "G"
        state.set_new_target("sub-agent")
        await _drain(state.create_task())

        assert state._tasks[0].requires_human_review is True

    async def test_automation_agent_no_auto_review(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_make_agent("auto-agent", "automation"), db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.new_title = "Auto task"
        state.new_goal = "G"
        state.set_new_target("auto-agent")
        await _drain(state.create_task())

        assert state._tasks[0].requires_human_review is False

    async def test_cannot_uncheck_review_for_subscription(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_make_agent("sub-agent", "subscription"), db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.set_new_target("sub-agent")
        assert state.new_requires_review is True
        # Try to uncheck — should be blocked
        state.set_new_requires_review(False)
        assert state.new_requires_review is True


class TestSelectDeselectTask:
    async def test_select_loads_events(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)

        state = _make_state(db)
        await _drain(state.on_load())

        # Create a task via state (which fires an event)
        state.new_title = "Detail task"
        state.new_goal = "G"
        await _drain(state.create_task())

        task_id = str(state._tasks[0].id)
        await state.select_task(task_id)

        assert state.selected_task_id == task_id
        assert len(state.selected_task_events) == 1
        assert state.selected_task_events[0]["event_type"] == "task_created"

    async def test_deselect_clears_state(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.new_title = "T"
        state.new_goal = "G"
        await _drain(state.create_task())

        task_id = str(state._tasks[0].id)
        await state.select_task(task_id)
        state.deselect_task()

        assert state.selected_task_id == ""
        assert state.selected_task_events == []

    async def test_update_status_refreshes_selected_events(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.new_title = "T"
        state.new_goal = "G"
        await _drain(state.create_task())

        task_id = str(state._tasks[0].id)
        await state.select_task(task_id)
        assert len(state.selected_task_events) == 1

        # Update status while selected — events should refresh
        await _drain(state.update_status([task_id, "executing"]))
        assert len(state.selected_task_events) == 2


class TestReviewFilter:
    async def test_review_filter_shows_only_review_tasks(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(requires_human_review=True, status="ready"), db)
        save_task(_t(requires_human_review=True, status="in_review"), db)
        save_task(_t(requires_human_review=False, status="ready"), db)
        save_task(_t(requires_human_review=True, status="completed"), db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.set_review_filter()
        assert state.review_filter is True
        assert len(state.tasks_list) == 2

    async def test_review_filter_toggles(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(requires_human_review=True, status="ready"), db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.set_review_filter()
        assert state.review_filter is True
        state.set_review_filter()
        assert state.review_filter is False


class TestCreateWithNewFields:
    async def test_create_with_acceptance_criteria_and_context(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.new_title = "Full task"
        state.new_goal = "G"
        state.new_description = "desc"
        state.new_acceptance_criteria = "ac"
        state.new_context = "ctx"
        await _drain(state.create_task())

        task = state._tasks[0]
        assert task.acceptance_criteria == "ac"
        assert task.context == "ctx"

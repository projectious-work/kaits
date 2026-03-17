"""Tests for TaskState — task UI state management (updated for DEC-026)."""

from __future__ import annotations

from kaits.db import init_db, load_task, save_task
from kaits.state.tasks import TaskState
from kaits.tasks import TaskDefinition


def _make_state(db_path: str = ":memory:") -> TaskState:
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


class TestTaskStateLoad:
    async def test_loads_tasks(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(title="Task A"), db)
        save_task(_t(title="Task B"), db)

        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.tasks_list) == 2

    async def test_empty_db_gives_empty_list(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.tasks_list == []


class TestTaskStateFilter:
    async def test_filter_by_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(status="draft"), db)
        save_task(_t(status="executing"), db)
        save_task(_t(status="completed"), db)

        state = _make_state(db)
        await _drain(state.on_load())

        state.status_filter = "executing"
        assert len(state.tasks_list) == 1
        assert state.tasks_list[0]["status"] == "executing"

    async def test_all_filter_shows_everything(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(status="draft"), db)
        save_task(_t(status="completed"), db)

        state = _make_state(db)
        await _drain(state.on_load())
        state.status_filter = "all"
        assert len(state.tasks_list) == 2


class TestTaskStateCreate:
    async def test_create_task(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_title = "New task"
        state.new_goal = "Do the thing."
        state.new_priority = "high"
        await _drain(state.create_task())

        assert state.create_errors == []
        assert state.show_create is False
        assert len(state._tasks) == 1
        assert state._tasks[0].title == "New task"
        assert state._tasks[0].priority == "high"
        assert state._tasks[0].source == "human"

    async def test_create_validates(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_title = ""
        state.new_goal = ""
        await _drain(state.create_task())
        assert len(state.create_errors) > 0

    async def test_create_with_target_sets_assigned_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_title = "Assigned task"
        state.new_goal = "G"
        state.new_target = "pm"
        await _drain(state.create_task())
        assert state._tasks[0].status == "assigned"
        assert state._tasks[0].target == "pm"

    async def test_create_unassigned_sets_draft_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_title = "Unassigned"
        state.new_goal = "G"
        state.new_target = "(unassigned)"
        await _drain(state.create_task())
        assert state._tasks[0].status == "draft"
        assert state._tasks[0].target == ""


class TestTaskStateUpdateStatus:
    async def test_update_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        tid = save_task(_t(), db)
        state = _make_state(db)
        await _drain(state.on_load())

        await _drain(state.update_status([str(tid), "completed"]))
        loaded = load_task(tid, db)
        assert loaded is not None
        assert loaded.status == "completed"


class TestTaskCounts:
    async def test_counts_by_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(status="draft"), db)
        save_task(_t(status="draft"), db)
        save_task(_t(status="executing"), db)

        state = _make_state(db)
        await _drain(state.on_load())
        counts = state.task_counts
        assert counts["all"] == "3"
        assert counts["draft"] == "2"
        assert counts["executing"] == "1"


class TestReviewCount:
    async def test_review_count(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(requires_human_review=True, status="ready"), db)
        save_task(_t(requires_human_review=True, status="in_review"), db)
        save_task(_t(requires_human_review=True, status="completed"), db)
        save_task(_t(requires_human_review=False, status="ready"), db)

        state = _make_state(db)
        await _drain(state.on_load())
        assert state.review_count == "2"

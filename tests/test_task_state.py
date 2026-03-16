"""Tests for TaskState — task UI state management."""

from __future__ import annotations

from kaits.db import init_db, load_task, save_task
from kaits.state.tasks import TaskState
from kaits.tasks import TaskDefinition


def _make_state(db_path: str = ":memory:") -> TaskState:
    state = TaskState()  # type: ignore[call-arg]
    state._db_path = db_path
    return state


def _t(**kw) -> TaskDefinition:
    defaults = {"title": "Test", "goal": "G"}
    defaults.update(kw)
    return TaskDefinition(**defaults)


class TestTaskStateLoad:
    async def test_loads_tasks(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(title="Task A"), db)
        save_task(_t(title="Task B"), db)

        state = _make_state(db)
        await state.on_load()
        assert len(state.tasks_list) == 2

    async def test_empty_db_gives_empty_list(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await state.on_load()
        assert state.tasks_list == []


class TestTaskStateFilter:
    async def test_filter_by_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(status="created"), db)
        save_task(_t(status="running"), db)
        save_task(_t(status="completed"), db)

        state = _make_state(db)
        await state.on_load()

        state.status_filter = "running"
        assert len(state.tasks_list) == 1
        assert state.tasks_list[0]["status"] == "running"

    async def test_all_filter_shows_everything(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(status="created"), db)
        save_task(_t(status="completed"), db)

        state = _make_state(db)
        await state.on_load()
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
        await state.create_task()

        assert state.create_errors == []
        assert state.show_create is False
        assert len(state._tasks) == 1
        assert state._tasks[0].title == "New task"
        assert state._tasks[0].priority == "high"

    async def test_create_validates(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_title = ""
        state.new_goal = ""
        await state.create_task()
        assert len(state.create_errors) > 0

    async def test_create_with_assignee_sets_assigned_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_title = "Assigned task"
        state.new_goal = "G"
        state.new_assignee = "pm"
        await state.create_task()
        assert state._tasks[0].status == "assigned"
        assert state._tasks[0].assignee == "pm"

    async def test_create_unassigned_sets_created_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_title = "Unassigned"
        state.new_goal = "G"
        state.new_assignee = "(unassigned)"
        await state.create_task()
        assert state._tasks[0].status == "created"
        assert state._tasks[0].assignee == ""


class TestTaskStateUpdateStatus:
    async def test_update_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        tid = save_task(_t(), db)
        state = _make_state(db)
        await state.on_load()

        await state.update_status([str(tid), "completed"])
        loaded = load_task(tid, db)
        assert loaded is not None
        assert loaded.status == "completed"


class TestTaskCounts:
    async def test_counts_by_status(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_t(status="created"), db)
        save_task(_t(status="created"), db)
        save_task(_t(status="running"), db)

        state = _make_state(db)
        await state.on_load()
        counts = state.task_counts
        assert counts["all"] == "3"
        assert counts["created"] == "2"
        assert counts["running"] == "1"

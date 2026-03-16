"""Tests for the task model and task DB operations."""

from __future__ import annotations

import pytest

from kaits.db import (
    delete_task,
    init_db,
    load_all_tasks,
    load_task,
    load_tasks_by_assignee,
    load_tasks_by_status,
    save_task,
    update_task,
)
from kaits.tasks import TaskDefinition, validate_task_data


# ---------------------------------------------------------------------------
# TaskDefinition and validation
# ---------------------------------------------------------------------------


class TestTaskDefinition:
    def test_defaults(self):
        t = TaskDefinition(title="Do thing", goal="Thing is done.")
        assert t.title == "Do thing"
        assert t.goal == "Thing is done."
        assert t.assignee == ""
        assert t.priority == "medium"
        assert t.status == "created"
        assert t.parent_id is None
        assert t.id is None


class TestValidateTaskData:
    def test_valid_task(self):
        assert validate_task_data({"title": "T", "goal": "G"}) == []

    def test_missing_title(self):
        errors = validate_task_data({"title": "", "goal": "G"})
        assert any("Title" in e for e in errors)

    def test_missing_goal(self):
        errors = validate_task_data({"title": "T", "goal": ""})
        assert any("Goal" in e for e in errors)

    def test_invalid_status(self):
        errors = validate_task_data({"title": "T", "goal": "G", "status": "invalid"})
        assert any("status" in e for e in errors)

    def test_invalid_priority(self):
        errors = validate_task_data({"title": "T", "goal": "G", "priority": "ultra"})
        assert any("priority" in e for e in errors)


# ---------------------------------------------------------------------------
# DB CRUD
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _make_task(**overrides) -> TaskDefinition:
    defaults = {"title": "Test task", "goal": "Test goal."}
    defaults.update(overrides)
    return TaskDefinition(**defaults)


class TestSaveAndLoadTask:
    def test_save_returns_id(self, db):
        task = _make_task()
        task_id = save_task(task, db)
        assert isinstance(task_id, int)
        assert task_id > 0

    def test_load_task_by_id(self, db):
        task = _make_task(title="Find me", assignee="assistant")
        task_id = save_task(task, db)
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.title == "Find me"
        assert loaded.assignee == "assistant"
        assert loaded.status == "created"
        assert loaded.id == task_id

    def test_load_nonexistent_returns_none(self, db):
        assert load_task(9999, db) is None

    def test_load_all_tasks(self, db):
        save_task(_make_task(title="A"), db)
        save_task(_make_task(title="B"), db)
        tasks = load_all_tasks(db)
        assert len(tasks) == 2

    def test_load_by_assignee(self, db):
        save_task(_make_task(assignee="alice"), db)
        save_task(_make_task(assignee="bob"), db)
        save_task(_make_task(assignee="alice"), db)
        assert len(load_tasks_by_assignee("alice", db)) == 2
        assert len(load_tasks_by_assignee("bob", db)) == 1

    def test_load_by_status(self, db):
        save_task(_make_task(status="created"), db)
        save_task(_make_task(status="running"), db)
        assert len(load_tasks_by_status("created", db)) == 1
        assert len(load_tasks_by_status("running", db)) == 1


class TestUpdateTask:
    def test_update_status(self, db):
        task_id = save_task(_make_task(), db)
        assert update_task(task_id, {"status": "running"}, db) is True
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.status == "running"

    def test_update_multiple_fields(self, db):
        task_id = save_task(_make_task(), db)
        update_task(task_id, {"title": "Updated", "priority": "high", "assignee": "pm"}, db)
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.title == "Updated"
        assert loaded.priority == "high"
        assert loaded.assignee == "pm"

    def test_update_nonexistent_returns_false(self, db):
        assert update_task(9999, {"status": "running"}, db) is False

    def test_update_ignores_invalid_keys(self, db):
        task_id = save_task(_make_task(), db)
        assert update_task(task_id, {"not_a_field": "x"}, db) is False

    def test_update_sets_updated_at(self, db):
        task_id = save_task(_make_task(), db)
        loaded_before = load_task(task_id, db)
        assert loaded_before is not None
        update_task(task_id, {"status": "completed"}, db)
        loaded_after = load_task(task_id, db)
        assert loaded_after is not None
        assert loaded_after.updated_at >= loaded_before.updated_at


class TestDeleteTask:
    def test_delete_existing(self, db):
        task_id = save_task(_make_task(), db)
        assert delete_task(task_id, db) is True
        assert load_task(task_id, db) is None

    def test_delete_nonexistent(self, db):
        assert delete_task(9999, db) is False


class TestTaskHierarchy:
    def test_parent_id_stored(self, db):
        parent_id = save_task(_make_task(title="Parent"), db)
        child_id = save_task(_make_task(title="Child", parent_id=parent_id), db)
        child = load_task(child_id, db)
        assert child is not None
        assert child.parent_id == parent_id

    def test_null_parent_id_for_top_level(self, db):
        task_id = save_task(_make_task(), db)
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.parent_id is None

"""Tests for the unified task model and task DB operations (DEC-026)."""

from __future__ import annotations

import pytest

from kaits.db import (
    delete_task,
    init_db,
    load_all_tasks,
    load_task,
    load_tasks_by_source,
    load_tasks_by_status,
    load_tasks_by_target,
    load_tasks_needing_review,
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
        assert t.source == ""
        assert t.target == ""
        assert t.requires_human_review is False
        assert t.description == ""
        assert t.priority == "medium"
        assert t.status == "draft"
        assert t.parent_id is None
        assert t.id is None

    def test_all_fields(self):
        t = TaskDefinition(
            title="Implement feature",
            goal="Feature works end-to-end",
            description="Build the heartbeat scheduler",
            source="human",
            target="developer-agent",
            requires_human_review=True,
            priority="high",
            status="ready",
        )
        assert t.source == "human"
        assert t.target == "developer-agent"
        assert t.requires_human_review is True
        assert t.description == "Build the heartbeat scheduler"


class TestValidateTaskData:
    def test_valid_task(self):
        assert validate_task_data({"title": "T", "goal": "G", "source": "human"}) == []

    def test_missing_title(self):
        errors = validate_task_data({"title": "", "goal": "G", "source": "human"})
        assert any("Title" in e for e in errors)

    def test_missing_goal(self):
        errors = validate_task_data({"title": "T", "goal": "", "source": "human"})
        assert any("Goal" in e for e in errors)

    def test_missing_source(self):
        errors = validate_task_data({"title": "T", "goal": "G", "source": ""})
        assert any("Source" in e for e in errors)

    def test_invalid_status(self):
        errors = validate_task_data({"title": "T", "goal": "G", "source": "human", "status": "invalid"})
        assert any("status" in e for e in errors)

    def test_invalid_priority(self):
        errors = validate_task_data({"title": "T", "goal": "G", "source": "human", "priority": "ultra"})
        assert any("priority" in e for e in errors)

    def test_subscription_target_requires_review(self):
        errors = validate_task_data(
            {
                "title": "T",
                "goal": "G",
                "source": "human",
                "target_agent_class": "subscription",
                "requires_human_review": False,
            }
        )
        assert any("subscription" in e.lower() for e in errors)

    def test_subscription_target_with_review_ok(self):
        errors = validate_task_data(
            {
                "title": "T",
                "goal": "G",
                "source": "human",
                "target_agent_class": "subscription",
                "requires_human_review": True,
            }
        )
        assert errors == []


# ---------------------------------------------------------------------------
# DB CRUD
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _make_task(**overrides) -> TaskDefinition:
    defaults = {"title": "Test task", "goal": "Test goal.", "source": "human"}
    defaults.update(overrides)
    return TaskDefinition(**defaults)


class TestSaveAndLoadTask:
    def test_save_returns_id(self, db):
        task = _make_task()
        task_id = save_task(task, db)
        assert isinstance(task_id, int)
        assert task_id > 0

    def test_load_task_by_id(self, db):
        task = _make_task(title="Find me", target="assistant", source="human")
        task_id = save_task(task, db)
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.title == "Find me"
        assert loaded.target == "assistant"
        assert loaded.source == "human"
        assert loaded.status == "draft"
        assert loaded.id == task_id

    def test_load_nonexistent_returns_none(self, db):
        assert load_task(9999, db) is None

    def test_load_all_tasks(self, db):
        save_task(_make_task(title="A"), db)
        save_task(_make_task(title="B"), db)
        tasks = load_all_tasks(db)
        assert len(tasks) == 2

    def test_load_by_target(self, db):
        save_task(_make_task(target="alice"), db)
        save_task(_make_task(target="bob"), db)
        save_task(_make_task(target="alice"), db)
        assert len(load_tasks_by_target("alice", db)) == 2
        assert len(load_tasks_by_target("bob", db)) == 1

    def test_load_by_source(self, db):
        save_task(_make_task(source="human"), db)
        save_task(_make_task(source="heartbeat-agent"), db)
        assert len(load_tasks_by_source("human", db)) == 1
        assert len(load_tasks_by_source("heartbeat-agent", db)) == 1

    def test_load_by_status(self, db):
        save_task(_make_task(status="draft"), db)
        save_task(_make_task(status="executing"), db)
        assert len(load_tasks_by_status("draft", db)) == 1
        assert len(load_tasks_by_status("executing", db)) == 1

    def test_load_needing_review(self, db):
        save_task(_make_task(requires_human_review=True, status="ready"), db)
        save_task(_make_task(requires_human_review=True, status="in_review"), db)
        save_task(_make_task(requires_human_review=True, status="completed"), db)
        save_task(_make_task(requires_human_review=False, status="ready"), db)
        review_tasks = load_tasks_needing_review(db)
        assert len(review_tasks) == 2


class TestUpdateTask:
    def test_update_status(self, db):
        task_id = save_task(_make_task(), db)
        assert update_task(task_id, {"status": "executing"}, db) is True
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.status == "executing"

    def test_update_multiple_fields(self, db):
        task_id = save_task(_make_task(), db)
        update_task(task_id, {"title": "Updated", "priority": "high", "target": "pm"}, db)
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.title == "Updated"
        assert loaded.priority == "high"
        assert loaded.target == "pm"

    def test_update_requires_human_review(self, db):
        task_id = save_task(_make_task(), db)
        update_task(task_id, {"requires_human_review": True}, db)
        loaded = load_task(task_id, db)
        assert loaded is not None
        assert loaded.requires_human_review is True

    def test_update_nonexistent_returns_false(self, db):
        assert update_task(9999, {"status": "executing"}, db) is False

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

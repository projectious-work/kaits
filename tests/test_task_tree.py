"""Tests for hierarchical task tree operations (updated for DEC-026)."""

from __future__ import annotations

import pytest

from kaits.db import init_db, load_task, save_task, update_task
from kaits.task_tree import (
    MAX_DEPTH,
    compute_aggregate_status,
    decompose_task,
    load_children,
    load_subtree,
    sync_parent_status,
)
from kaits.tasks import TaskDefinition


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _t(title: str = "Task", goal: str = "G", **kw) -> TaskDefinition:
    kw.setdefault("source", "human")
    return TaskDefinition(title=title, goal=goal, **kw)


class TestLoadChildren:
    def test_returns_direct_children(self, db):
        pid = save_task(_t("Parent"), db)
        c1 = save_task(_t("Child 1", parent_id=pid), db)
        c2 = save_task(_t("Child 2", parent_id=pid), db)
        save_task(_t("Unrelated"), db)
        children = load_children(pid, db)
        assert len(children) == 2
        assert {c.id for c in children} == {c1, c2}

    def test_empty_when_no_children(self, db):
        pid = save_task(_t("Leaf"), db)
        assert load_children(pid, db) == []


class TestLoadSubtree:
    def test_loads_nested_tree(self, db):
        root = save_task(_t("Root"), db)
        child = save_task(_t("Child", parent_id=root), db)
        save_task(_t("Grandchild", parent_id=child), db)

        tree = load_subtree(root, db)
        assert tree["task"].title == "Root"
        assert len(tree["children"]) == 1
        assert tree["children"][0]["task"].title == "Child"
        assert len(tree["children"][0]["children"]) == 1
        assert tree["children"][0]["children"][0]["task"].title == "Grandchild"

    def test_nonexistent_root_returns_empty(self, db):
        assert load_subtree(9999, db) == {}

    def test_leaf_has_empty_children(self, db):
        tid = save_task(_t("Leaf"), db)
        tree = load_subtree(tid, db)
        assert tree["children"] == []


class TestDecompose:
    def test_creates_children(self, db):
        pid = save_task(_t("Parent"), db)
        ids = decompose_task(
            pid,
            [
                {"title": "Sub 1", "goal": "Do 1"},
                {"title": "Sub 2", "goal": "Do 2"},
            ],
            db,
        )
        assert len(ids) == 2
        children = load_children(pid, db)
        assert len(children) == 2
        assert children[0].parent_id == pid

    def test_inherits_parent_target(self, db):
        pid = save_task(_t("Parent", target="pm"), db)
        ids = decompose_task(pid, [{"title": "Sub", "goal": "G"}], db)
        child = load_task(ids[0], db)
        assert child is not None
        assert child.target == "pm"

    def test_child_can_override_target(self, db):
        pid = save_task(_t("Parent", target="pm"), db)
        ids = decompose_task(pid, [{"title": "Sub", "goal": "G", "target": "dev"}], db)
        child = load_task(ids[0], db)
        assert child is not None
        assert child.target == "dev"

    def test_inherits_parent_source(self, db):
        pid = save_task(_t("Parent", source="heartbeat-agent"), db)
        ids = decompose_task(pid, [{"title": "Sub", "goal": "G"}], db)
        child = load_task(ids[0], db)
        assert child is not None
        assert child.source == "heartbeat-agent"

    def test_inherits_review_flag(self, db):
        pid = save_task(_t("Parent", requires_human_review=True), db)
        ids = decompose_task(pid, [{"title": "Sub", "goal": "G"}], db)
        child = load_task(ids[0], db)
        assert child is not None
        assert child.requires_human_review is True

    def test_raises_on_nonexistent_parent(self, db):
        with pytest.raises(ValueError, match="does not exist"):
            decompose_task(9999, [{"title": "Sub", "goal": "G"}], db)

    def test_raises_on_max_depth(self, db):
        current_id = save_task(_t("Level 0"), db)
        for i in range(1, MAX_DEPTH + 1):
            current_id = save_task(_t(f"Level {i}", parent_id=current_id), db)
        with pytest.raises(ValueError, match="depth"):
            decompose_task(current_id, [{"title": "Too deep", "goal": "G"}], db)


class TestComputeAggregateStatus:
    def test_leaf_returns_own_status(self, db):
        tid = save_task(_t(status="executing"), db)
        assert compute_aggregate_status(tid, db) == "executing"

    def test_all_completed(self, db):
        pid = save_task(_t("Parent"), db)
        save_task(_t(status="completed", parent_id=pid), db)
        save_task(_t(status="completed", parent_id=pid), db)
        assert compute_aggregate_status(pid, db) == "completed"

    def test_any_failed(self, db):
        pid = save_task(_t("Parent"), db)
        save_task(_t(status="completed", parent_id=pid), db)
        save_task(_t(status="failed", parent_id=pid), db)
        assert compute_aggregate_status(pid, db) == "failed"

    def test_any_executing(self, db):
        pid = save_task(_t("Parent"), db)
        save_task(_t(status="completed", parent_id=pid), db)
        save_task(_t(status="executing", parent_id=pid), db)
        assert compute_aggregate_status(pid, db) == "executing"

    def test_any_in_review(self, db):
        pid = save_task(_t("Parent"), db)
        save_task(_t(status="assigned", parent_id=pid), db)
        save_task(_t(status="in_review", parent_id=pid), db)
        assert compute_aggregate_status(pid, db) == "in_review"

    def test_any_paused(self, db):
        pid = save_task(_t("Parent"), db)
        save_task(_t(status="draft", parent_id=pid), db)
        save_task(_t(status="paused", parent_id=pid), db)
        assert compute_aggregate_status(pid, db) == "paused"

    def test_all_draft(self, db):
        pid = save_task(_t("Parent"), db)
        save_task(_t(status="draft", parent_id=pid), db)
        save_task(_t(status="draft", parent_id=pid), db)
        assert compute_aggregate_status(pid, db) == "draft"


class TestSyncParentStatus:
    def test_updates_parent_on_child_completion(self, db):
        pid = save_task(_t("Parent"), db)
        save_task(_t(status="completed", parent_id=pid), db)
        c2 = save_task(_t(status="executing", parent_id=pid), db)

        update_task(c2, {"status": "completed"}, db)
        result = sync_parent_status(c2, db)

        assert result == "completed"
        parent = load_task(pid, db)
        assert parent is not None
        assert parent.status == "completed"

    def test_returns_none_for_root_task(self, db):
        tid = save_task(_t("Root"), db)
        assert sync_parent_status(tid, db) is None

    def test_propagates_up_tree(self, db):
        root = save_task(_t("Root"), db)
        mid = save_task(_t("Mid", parent_id=root), db)
        leaf = save_task(_t("Leaf", parent_id=mid, status="executing"), db)

        update_task(leaf, {"status": "completed"}, db)
        sync_parent_status(leaf, db)

        mid_loaded = load_task(mid, db)
        root_loaded = load_task(root, db)
        assert mid_loaded is not None
        assert mid_loaded.status == "completed"
        assert root_loaded is not None
        assert root_loaded.status == "completed"

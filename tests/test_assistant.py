"""Tests for the personal assistant (BACK-047, DEC-024, DEC-026)."""

from __future__ import annotations

import pytest

from kaits.assistant import (
    ASSISTANT_AGENT_NAME,
    DEFAULT_ASSISTANT_DEF,
    assign_task,
    create_task_from_input,
    evaluate_for_heartbeat,
    get_task_summary,
)
from kaits.db import init_db, load_task, save_task
from kaits.event_log import (
    EVENT_REVIEW_REQUESTED,
    EVENT_TASK_ASSIGNED,
    EVENT_TASK_CREATED,
    count_events,
)
from kaits.tasks import TaskDefinition


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _t(**kw) -> TaskDefinition:
    defaults = {"title": "Test", "goal": "G", "source": "human"}
    defaults.update(kw)
    return TaskDefinition(**defaults)


# ---------------------------------------------------------------------------
# Default assistant definition
# ---------------------------------------------------------------------------


class TestDefaultAssistant:
    def test_has_correct_name(self):
        assert DEFAULT_ASSISTANT_DEF.name == ASSISTANT_AGENT_NAME

    def test_is_subscription_class(self):
        assert DEFAULT_ASSISTANT_DEF.agent_class == "subscription"

    def test_has_system_prompt(self):
        assert "personal assistant" in DEFAULT_ASSISTANT_DEF.system_prompt.lower()

    def test_has_personality(self):
        assert DEFAULT_ASSISTANT_DEF.traits != ""
        assert DEFAULT_ASSISTANT_DEF.guidelines != ""


# ---------------------------------------------------------------------------
# Task creation
# ---------------------------------------------------------------------------


class TestCreateTaskFromInput:
    def test_creates_task_with_valid_input(self, db):
        task_id, errors = create_task_from_input(
            title="Fix the login bug",
            goal="Login works for all users",
            source="human",
            db_path=db,
        )
        assert errors == []
        assert task_id is not None
        assert task_id > 0

        task = load_task(task_id, db)
        assert task is not None
        assert task.title == "Fix the login bug"
        assert task.source == "human"
        assert task.status == "draft"

    def test_creates_assigned_task_when_target_set(self, db):
        task_id, errors = create_task_from_input(
            title="Research competitors",
            goal="Report with 5 competitors",
            target="researcher",
            source="human",
            db_path=db,
        )
        assert errors == []
        task = load_task(task_id, db)
        assert task is not None
        assert task.status == "assigned"
        assert task.target == "researcher"

    def test_rejects_missing_title(self, db):
        task_id, errors = create_task_from_input(title="", goal="G", source="human", db_path=db)
        assert task_id is None
        assert any("Title" in e for e in errors)

    def test_rejects_missing_goal(self, db):
        task_id, errors = create_task_from_input(title="T", goal="", source="human", db_path=db)
        assert task_id is None
        assert any("Goal" in e for e in errors)

    def test_logs_creation_event(self, db):
        task_id, _ = create_task_from_input(
            title="Task A",
            goal="Do A",
            source="human",
            db_path=db,
        )
        assert task_id is not None
        assert count_events(event_type=EVENT_TASK_CREATED, task_id=task_id, db_path=db) == 1

    def test_logs_review_request_for_subscription_target(self, db):
        task_id, _ = create_task_from_input(
            title="Heavy analysis",
            goal="Deep research",
            target="claude-max",
            requires_human_review=True,
            source="human",
            db_path=db,
        )
        assert task_id is not None
        assert count_events(event_type=EVENT_REVIEW_REQUESTED, task_id=task_id, db_path=db) == 1

    def test_agent_as_source(self, db):
        task_id, errors = create_task_from_input(
            title="Follow-up from heartbeat",
            goal="Investigate anomaly",
            source="heartbeat-monitor",
            db_path=db,
        )
        assert errors == []
        task = load_task(task_id, db)
        assert task is not None
        assert task.source == "heartbeat-monitor"

    def test_with_description(self, db):
        task_id, _ = create_task_from_input(
            title="Implement feature",
            goal="Feature works",
            description="Scope: add heartbeat to the scheduler\nContext: see DEC-026",
            source="human",
            db_path=db,
        )
        task = load_task(task_id, db)
        assert task is not None
        assert "heartbeat" in task.description

    def test_with_parent(self, db):
        parent_id = save_task(_t(title="Parent"), db)
        task_id, _ = create_task_from_input(
            title="Child task",
            goal="Sub-goal",
            source="human",
            parent_id=parent_id,
            db_path=db,
        )
        task = load_task(task_id, db)
        assert task is not None
        assert task.parent_id == parent_id


# ---------------------------------------------------------------------------
# Task assignment
# ---------------------------------------------------------------------------


class TestAssignTask:
    def test_assigns_to_target(self, db):
        task_id = save_task(_t(status="draft"), db)
        result = assign_task(task_id, "developer", db_path=db)
        assert result is True

        task = load_task(task_id, db)
        assert task is not None
        assert task.target == "developer"
        assert task.status == "assigned"

    def test_logs_assignment_event(self, db):
        task_id = save_task(_t(), db)
        assign_task(task_id, "dev", db_path=db)
        assert count_events(event_type=EVENT_TASK_ASSIGNED, task_id=task_id, db_path=db) == 1

    def test_flags_review_for_subscription(self, db):
        task_id = save_task(_t(), db)
        assign_task(task_id, "claude-max", requires_human_review=True, db_path=db)
        assert count_events(event_type=EVENT_REVIEW_REQUESTED, task_id=task_id, db_path=db) == 1

    def test_nonexistent_task_returns_false(self, db):
        assert assign_task(9999, "dev", db_path=db) is False


# ---------------------------------------------------------------------------
# Task summary
# ---------------------------------------------------------------------------


class TestGetTaskSummary:
    def test_empty_db(self, db):
        summary = get_task_summary(db)
        assert summary.total == 0
        assert summary.drafts == 0

    def test_counts_statuses(self, db):
        save_task(_t(status="draft"), db)
        save_task(_t(status="draft"), db)
        save_task(_t(status="executing"), db)
        save_task(_t(status="completed"), db)
        save_task(_t(status="failed"), db)

        summary = get_task_summary(db)
        assert summary.total == 5
        assert summary.drafts == 2
        assert summary.executing == 1
        assert summary.completed == 1
        assert summary.failed == 1

    def test_counts_needing_review(self, db):
        save_task(_t(requires_human_review=True, status="ready"), db)
        save_task(_t(requires_human_review=True, status="in_review"), db)
        save_task(_t(requires_human_review=True, status="completed"), db)
        save_task(_t(requires_human_review=False, status="ready"), db)

        summary = get_task_summary(db)
        assert summary.needing_review == 2

    def test_counts_by_target(self, db):
        save_task(_t(target="dev"), db)
        save_task(_t(target="dev"), db)
        save_task(_t(target="researcher"), db)

        summary = get_task_summary(db)
        assert summary.tasks_by_target["dev"] == 2
        assert summary.tasks_by_target["researcher"] == 1


# ---------------------------------------------------------------------------
# Heartbeat evaluation
# ---------------------------------------------------------------------------


class TestEvaluateForHeartbeat:
    async def test_returns_none_when_nothing_to_do(self, db):
        result = await evaluate_for_heartbeat(ASSISTANT_AGENT_NAME, db)
        assert result is None  # HEARTBEAT_OK

    async def test_flags_drafts(self, db):
        save_task(_t(status="draft"), db)
        result = await evaluate_for_heartbeat(ASSISTANT_AGENT_NAME, db)
        assert result is not None
        assert "draft" in result

    async def test_flags_failed_tasks(self, db):
        save_task(_t(status="failed"), db)
        result = await evaluate_for_heartbeat(ASSISTANT_AGENT_NAME, db)
        assert result is not None
        assert "failed" in result

    async def test_flags_review_needed(self, db):
        save_task(_t(requires_human_review=True, status="in_review"), db)
        result = await evaluate_for_heartbeat(ASSISTANT_AGENT_NAME, db)
        assert result is not None
        assert "review" in result

    async def test_ok_when_all_completed(self, db):
        save_task(_t(status="completed"), db)
        save_task(_t(status="completed"), db)
        result = await evaluate_for_heartbeat(ASSISTANT_AGENT_NAME, db)
        assert result is None

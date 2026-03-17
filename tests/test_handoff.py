"""Tests for the agent-to-agent handoff protocol (BACK-023)."""

from __future__ import annotations

import pytest

from kaits.db import init_db, load_task, save_task
from kaits.event_log import (
    EVENT_HANDOFF_ACCEPTED,
    EVENT_HANDOFF_CREATED,
    EVENT_HANDOFF_REJECTED,
    EVENT_TASK_ASSIGNED,
    count_events,
    load_events_by_task,
)
from kaits.handoff import Handoff, accept_handoff, create_handoff, reject_handoff
from kaits.tasks import TaskDefinition


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _task(**kw) -> TaskDefinition:
    defaults = {
        "title": "Test task",
        "goal": "Complete the work",
        "source": "human",
        "target": "developer",
        "status": "executing",
    }
    defaults.update(kw)
    return TaskDefinition(**defaults)


# ---------------------------------------------------------------------------
# create_handoff
# ---------------------------------------------------------------------------


class TestCreateHandoff:
    def test_returns_handoff_dataclass(self, db):
        task_id = save_task(_task(), db)
        handoff = create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Implementation complete",
            db_path=db,
        )
        assert handoff is not None
        assert isinstance(handoff, Handoff)

    def test_handoff_has_correct_fields(self, db):
        task_id = save_task(_task(), db)
        handoff = create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="All unit tests pass",
            context="Edge case: empty inputs handled in line 42",
            db_path=db,
        )
        assert handoff is not None
        assert handoff.task_id == task_id
        assert handoff.from_agent == "developer"
        assert handoff.to_agent == "qa-engineer"
        assert handoff.summary == "All unit tests pass"
        assert handoff.context == "Edge case: empty inputs handled in line 42"
        assert handoff.status == "pending"

    def test_updates_task_target(self, db):
        task_id = save_task(_task(target="developer"), db)
        create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            db_path=db,
        )
        task = load_task(task_id, db)
        assert task is not None
        assert task.target == "qa-engineer"

    def test_sets_task_status_to_assigned(self, db):
        task_id = save_task(_task(status="executing"), db)
        create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            db_path=db,
        )
        task = load_task(task_id, db)
        assert task is not None
        assert task.status == "assigned"

    def test_fires_handoff_created_event(self, db):
        task_id = save_task(_task(), db)
        create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            db_path=db,
        )
        assert count_events(EVENT_HANDOFF_CREATED, task_id=task_id, db_path=db) == 1

    def test_fires_task_assigned_event(self, db):
        task_id = save_task(_task(), db)
        create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            db_path=db,
        )
        assert count_events(EVENT_TASK_ASSIGNED, task_id=task_id, db_path=db) == 1

    def test_event_payload_contains_summary_and_context(self, db):
        task_id = save_task(_task(), db)
        create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Tests pass",
            context="Check edge cases in module X",
            db_path=db,
        )
        events = load_events_by_task(task_id, db)
        handoff_event = next(e for e in events if e.event_type == EVENT_HANDOFF_CREATED)
        assert handoff_event.payload["summary"] == "Tests pass"
        assert handoff_event.payload["context"] == "Check edge cases in module X"
        assert handoff_event.payload["from_agent"] == "developer"
        assert handoff_event.payload["to_agent"] == "qa-engineer"

    def test_with_artifacts(self, db):
        task_id = save_task(_task(), db)
        artifacts = ["kaits/handoff.py", "tests/test_handoff.py", "docs/design.md"]
        handoff = create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            artifacts=artifacts,
            db_path=db,
        )
        assert handoff is not None
        assert handoff.artifacts == artifacts

        # Artifacts also appear in the event payload
        events = load_events_by_task(task_id, db)
        handoff_event = next(e for e in events if e.event_type == EVENT_HANDOFF_CREATED)
        assert handoff_event.payload["artifacts"] == artifacts

    def test_empty_artifacts_defaults_to_empty_list(self, db):
        task_id = save_task(_task(), db)
        handoff = create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            db_path=db,
        )
        assert handoff is not None
        assert handoff.artifacts == []

    def test_nonexistent_task_returns_none(self, db):
        result = create_handoff(
            task_id=9999,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            db_path=db,
        )
        assert result is None

    def test_nonexistent_task_fires_no_events(self, db):
        create_handoff(
            task_id=9999,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done",
            db_path=db,
        )
        assert count_events(EVENT_HANDOFF_CREATED, db_path=db) == 0

    def test_records_previous_target_in_event(self, db):
        task_id = save_task(_task(target="architect"), db)
        create_handoff(
            task_id=task_id,
            from_agent="architect",
            to_agent="developer",
            summary="Design complete",
            db_path=db,
        )
        events = load_events_by_task(task_id, db)
        handoff_event = next(e for e in events if e.event_type == EVENT_HANDOFF_CREATED)
        assert handoff_event.payload["previous_target"] == "architect"


# ---------------------------------------------------------------------------
# accept_handoff
# ---------------------------------------------------------------------------


class TestAcceptHandoff:
    def test_returns_true_on_success(self, db):
        task_id = save_task(_task(status="assigned"), db)
        result = accept_handoff(task_id, "qa-engineer", db_path=db)
        assert result is True

    def test_transitions_task_to_executing(self, db):
        task_id = save_task(_task(status="assigned"), db)
        accept_handoff(task_id, "qa-engineer", db_path=db)
        task = load_task(task_id, db)
        assert task is not None
        assert task.status == "executing"

    def test_fires_handoff_accepted_event(self, db):
        task_id = save_task(_task(), db)
        accept_handoff(task_id, "qa-engineer", db_path=db)
        assert count_events(EVENT_HANDOFF_ACCEPTED, task_id=task_id, db_path=db) == 1

    def test_event_payload_contains_agent_name(self, db):
        task_id = save_task(_task(), db)
        accept_handoff(task_id, "qa-engineer", db_path=db)
        events = load_events_by_task(task_id, db)
        accepted_event = next(e for e in events if e.event_type == EVENT_HANDOFF_ACCEPTED)
        assert accepted_event.payload["agent"] == "qa-engineer"

    def test_nonexistent_task_returns_false(self, db):
        result = accept_handoff(9999, "qa-engineer", db_path=db)
        assert result is False

    def test_nonexistent_task_fires_no_events(self, db):
        accept_handoff(9999, "qa-engineer", db_path=db)
        assert count_events(EVENT_HANDOFF_ACCEPTED, db_path=db) == 0


# ---------------------------------------------------------------------------
# reject_handoff
# ---------------------------------------------------------------------------


class TestRejectHandoff:
    def test_returns_true_on_success(self, db):
        task_id = save_task(_task(), db)
        result = reject_handoff(task_id, "qa-engineer", "Needs more tests", db_path=db)
        assert result is True

    def test_fires_handoff_rejected_event(self, db):
        task_id = save_task(_task(), db)
        reject_handoff(task_id, "qa-engineer", "Missing context", db_path=db)
        assert count_events(EVENT_HANDOFF_REJECTED, task_id=task_id, db_path=db) == 1

    def test_event_payload_contains_reason(self, db):
        task_id = save_task(_task(), db)
        reject_handoff(task_id, "qa-engineer", "Tests are missing regression coverage", db_path=db)
        events = load_events_by_task(task_id, db)
        rejected_event = next(e for e in events if e.event_type == EVENT_HANDOFF_REJECTED)
        assert "regression" in rejected_event.payload["reason"]
        assert rejected_event.payload["agent"] == "qa-engineer"

    def test_restores_original_agent_after_handoff(self, db):
        # Developer had the task, handed off to QA, QA rejects
        task_id = save_task(_task(target="developer", status="executing"), db)
        create_handoff(
            task_id=task_id,
            from_agent="developer",
            to_agent="qa-engineer",
            summary="Done, please test",
            db_path=db,
        )
        reject_handoff(task_id, "qa-engineer", "Acceptance criteria unclear", db_path=db)

        task = load_task(task_id, db)
        assert task is not None
        assert task.target == "developer"

    def test_sets_status_to_assigned_on_rejection(self, db):
        task_id = save_task(_task(status="assigned"), db)
        create_handoff(task_id, "developer", "qa-engineer", "Done", db_path=db)
        reject_handoff(task_id, "qa-engineer", "Bad", db_path=db)
        task = load_task(task_id, db)
        assert task is not None
        assert task.status == "assigned"

    def test_nonexistent_task_returns_false(self, db):
        result = reject_handoff(9999, "qa-engineer", "No such task", db_path=db)
        assert result is False

    def test_nonexistent_task_fires_no_events(self, db):
        reject_handoff(9999, "qa-engineer", "No such task", db_path=db)
        assert count_events(EVENT_HANDOFF_REJECTED, db_path=db) == 0

    def test_rejection_records_returned_to_in_payload(self, db):
        task_id = save_task(_task(target="architect"), db)
        create_handoff(task_id, "architect", "developer", "Design done", db_path=db)
        reject_handoff(task_id, "developer", "Need more detail", db_path=db)
        events = load_events_by_task(task_id, db)
        rejected_event = next(e for e in events if e.event_type == EVENT_HANDOFF_REJECTED)
        assert rejected_event.payload["returned_to"] == "architect"


# ---------------------------------------------------------------------------
# Sequential handoffs (agent A → B → C)
# ---------------------------------------------------------------------------


class TestSequentialHandoffs:
    def test_three_agent_chain(self, db):
        """Test a full A → B → C handoff chain."""
        task_id = save_task(_task(target="architect", status="executing"), db)

        # Architect hands off to Developer
        h1 = create_handoff(task_id, "architect", "developer", "Design complete", db_path=db)
        assert h1 is not None

        task = load_task(task_id, db)
        assert task is not None
        assert task.target == "developer"

        # Developer accepts and works
        accept_handoff(task_id, "developer", db_path=db)
        task = load_task(task_id, db)
        assert task is not None
        assert task.status == "executing"

        # Developer hands off to QA
        h2 = create_handoff(
            task_id,
            "developer",
            "qa-engineer",
            "Implementation done",
            artifacts=["kaits/feature.py"],
            db_path=db,
        )
        assert h2 is not None

        task = load_task(task_id, db)
        assert task is not None
        assert task.target == "qa-engineer"

        # QA accepts
        accept_handoff(task_id, "qa-engineer", db_path=db)
        task = load_task(task_id, db)
        assert task is not None
        assert task.status == "executing"

    def test_three_agent_chain_event_count(self, db):
        """The full chain should produce the right number of events."""
        task_id = save_task(_task(target="architect", status="executing"), db)

        create_handoff(task_id, "architect", "developer", "Design done", db_path=db)
        accept_handoff(task_id, "developer", db_path=db)
        create_handoff(task_id, "developer", "qa-engineer", "Impl done", db_path=db)
        accept_handoff(task_id, "qa-engineer", db_path=db)

        # 2 handoff_created, 2 handoff_accepted, 2 task_assigned
        assert count_events(EVENT_HANDOFF_CREATED, task_id=task_id, db_path=db) == 2
        assert count_events(EVENT_HANDOFF_ACCEPTED, task_id=task_id, db_path=db) == 2
        assert count_events(EVENT_TASK_ASSIGNED, task_id=task_id, db_path=db) == 2

    def test_reject_mid_chain_restores_correct_agent(self, db):
        """QA rejects; work goes back to Developer, not Architect."""
        task_id = save_task(_task(target="architect", status="executing"), db)

        create_handoff(task_id, "architect", "developer", "Design done", db_path=db)
        accept_handoff(task_id, "developer", db_path=db)
        create_handoff(task_id, "developer", "qa-engineer", "Impl done", db_path=db)
        reject_handoff(task_id, "qa-engineer", "Needs unit tests", db_path=db)

        task = load_task(task_id, db)
        assert task is not None
        # Should go back to developer (the most recent from_agent), not architect
        assert task.target == "developer"

    def test_full_event_log_ordered_correctly(self, db):
        """Events appear in chronological order across a chain."""
        task_id = save_task(_task(target="architect", status="executing"), db)
        create_handoff(task_id, "architect", "developer", "Design done", db_path=db)
        accept_handoff(task_id, "developer", db_path=db)
        create_handoff(task_id, "developer", "qa-engineer", "Impl done", db_path=db)

        events = load_events_by_task(task_id, db)
        event_types = [e.event_type for e in events]

        # Order: handoff_created(arch→dev), task_assigned, handoff_accepted, handoff_created(dev→qa), task_assigned
        assert event_types.index(EVENT_HANDOFF_CREATED) < event_types.index(EVENT_HANDOFF_ACCEPTED)

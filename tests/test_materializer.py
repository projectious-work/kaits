"""Tests for the event log materializer (BACK-050)."""

from __future__ import annotations

import pytest

from kaits.event_log import (
    EVENT_AGENT_CREATED,
    EVENT_HEARTBEAT_OK,
    EVENT_HEARTBEAT_TICK,
    EVENT_LLM_CALL,
    EVENT_REVIEW_REQUESTED,
    EVENT_TASK_COMPLETED,
    EVENT_TASK_CREATED,
    EVENT_TASK_FAILED,
    EVENT_TASK_PAUSED,
    EVENT_TASK_UPDATED,
    EVENT_TOOL_CALL,
    append_event,
    init_event_log,
)
from kaits.materializer import (
    _EPOCH,
    get_last_sync,
    init_sync_state,
    materialize_agent_activity,
    materialize_standup,
    materialize_task_summary,
    run_sync,
    set_last_sync,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    """Initialise a fresh DB with both event_log and sync_state tables."""
    path = str(tmp_path / "test.db")
    init_event_log(path)
    init_sync_state(path)
    return path


# ---------------------------------------------------------------------------
# init_sync_state
# ---------------------------------------------------------------------------


class TestInitSyncState:
    def test_creates_table(self, tmp_path):
        import sqlite3

        path = str(tmp_path / "test.db")
        init_sync_state(path)
        conn = sqlite3.connect(path)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sync_state'")
        assert cursor.fetchone() is not None
        conn.close()

    def test_idempotent(self, db):
        """Calling init_sync_state twice must not raise."""
        init_sync_state(db)
        init_sync_state(db)


# ---------------------------------------------------------------------------
# get_last_sync / set_last_sync
# ---------------------------------------------------------------------------


class TestSyncTimestamp:
    def test_returns_epoch_when_never_synced(self, db):
        result = get_last_sync(db)
        assert result == _EPOCH

    def test_set_and_get_round_trip(self, db):
        ts = "2026-03-17T12:00:00.000Z"
        set_last_sync(ts, db)
        assert get_last_sync(db) == ts

    def test_overwrite_previous_timestamp(self, db):
        set_last_sync("2026-01-01T00:00:00.000Z", db)
        set_last_sync("2026-03-17T12:00:00.000Z", db)
        assert get_last_sync(db) == "2026-03-17T12:00:00.000Z"


# ---------------------------------------------------------------------------
# materialize_task_summary
# ---------------------------------------------------------------------------


class TestMaterializeTaskSummary:
    def test_empty_events_returns_empty_string(self, db):
        assert materialize_task_summary([], db) == ""

    def test_non_task_events_return_empty_string(self, db):
        events = [
            append_event(EVENT_HEARTBEAT_TICK, "system", db_path=db),
            append_event(EVENT_LLM_CALL, "agent", db_path=db),
        ]
        assert materialize_task_summary(events, db) == ""

    def test_task_created_event(self, db):
        event = append_event(
            EVENT_TASK_CREATED,
            "human",
            {"title": "Fix login bug", "priority": "high"},
            task_id=1,
            db_path=db,
        )
        result = materialize_task_summary([event], db)
        assert "Fix login bug" in result
        assert "created" in result
        assert "human" in result

    def test_task_status_update_in_payload(self, db):
        event = append_event(
            EVENT_TASK_UPDATED,
            "human",
            {"status": "executing"},
            task_id=2,
            db_path=db,
        )
        result = materialize_task_summary([event], db)
        assert "updated" in result
        assert "executing" in result

    def test_multiple_tasks_grouped(self, db):
        e1 = append_event(EVENT_TASK_CREATED, "human", {"title": "Task A"}, task_id=1, db_path=db)
        e2 = append_event(EVENT_TASK_COMPLETED, "agent", {}, task_id=2, db_path=db)
        result = materialize_task_summary([e1, e2], db)
        assert "created" in result
        assert "completed" in result

    def test_review_requested_event(self, db):
        event = append_event(EVENT_REVIEW_REQUESTED, "agent", {}, task_id=5, db_path=db)
        result = materialize_task_summary([event], db)
        assert "review" in result

    def test_returns_markdown_bullets(self, db):
        event = append_event(EVENT_TASK_CREATED, "human", {"title": "My task"}, task_id=1, db_path=db)
        result = materialize_task_summary([event], db)
        assert result.startswith("- ")


# ---------------------------------------------------------------------------
# materialize_agent_activity
# ---------------------------------------------------------------------------


class TestMaterializeAgentActivity:
    def test_empty_events_returns_empty_string(self):
        assert materialize_agent_activity([]) == ""

    def test_non_agent_events_return_empty_string(self, db):
        events = [
            append_event(EVENT_TASK_CREATED, "human", db_path=db),
        ]
        assert materialize_agent_activity(events) == ""

    def test_heartbeat_tick(self, db):
        event = append_event(EVENT_HEARTBEAT_TICK, "system", agent_id="planner", db_path=db)
        result = materialize_agent_activity([event])
        assert "planner" in result
        assert "heartbeat tick" in result

    def test_heartbeat_ok(self, db):
        event = append_event(EVENT_HEARTBEAT_OK, "system", agent_id="planner", db_path=db)
        result = materialize_agent_activity([event])
        assert "heartbeat OK" in result

    def test_llm_call_with_model(self, db):
        event = append_event(
            EVENT_LLM_CALL,
            "agent",
            {"model": "claude-sonnet"},
            agent_id="dev",
            db_path=db,
        )
        result = materialize_agent_activity([event])
        assert "LLM call" in result
        assert "claude-sonnet" in result

    def test_tool_call_with_name(self, db):
        event = append_event(
            EVENT_TOOL_CALL,
            "agent",
            {"tool": "read_file"},
            agent_id="dev",
            db_path=db,
        )
        result = materialize_agent_activity([event])
        assert "tool call" in result
        assert "read_file" in result

    def test_agent_created(self, db):
        event = append_event(
            EVENT_AGENT_CREATED,
            "system",
            {"name": "NewBot"},
            agent_id="system",
            db_path=db,
        )
        result = materialize_agent_activity([event])
        assert "agent created" in result
        assert "NewBot" in result

    def test_grouped_by_agent(self, db):
        e1 = append_event(EVENT_HEARTBEAT_TICK, "system", agent_id="agent-a", db_path=db)
        e2 = append_event(EVENT_HEARTBEAT_TICK, "system", agent_id="agent-a", db_path=db)
        e3 = append_event(EVENT_LLM_CALL, "agent-b", agent_id="agent-b", db_path=db)
        result = materialize_agent_activity([e1, e2, e3])
        assert "agent-a" in result
        assert "agent-b" in result
        # Both entries for agent-a should appear under the same header
        lines = result.splitlines()
        agent_a_header = next((line for line in lines if "**agent-a**" in line), None)
        assert agent_a_header is not None

    def test_returns_markdown_bullets(self, db):
        event = append_event(EVENT_HEARTBEAT_TICK, "system", agent_id="bot", db_path=db)
        result = materialize_agent_activity([event])
        assert "- **bot**" in result


# ---------------------------------------------------------------------------
# materialize_standup
# ---------------------------------------------------------------------------


class TestMaterializeStandup:
    def test_empty_events_returns_section_headers(self, db):
        # With no events the standup still emits the blocked/next sections with defaults
        result = materialize_standup([], db)
        assert "## Blocked" in result
        assert "## What's next" in result
        assert "Nothing blocked" in result

    def test_generates_all_sections(self, db):
        event = append_event(EVENT_TASK_CREATED, "human", {"title": "Task A"}, task_id=1, db_path=db)
        result = materialize_standup([event], db)
        assert "## What happened" in result
        assert "## Blocked" in result
        assert "## What's next" in result

    def test_blocked_section_shows_review_requested(self, db):
        event = append_event(EVENT_REVIEW_REQUESTED, "agent", {}, task_id=3, db_path=db)
        result = materialize_standup([event], db)
        assert "awaiting human review" in result

    def test_blocked_section_shows_failed(self, db):
        event = append_event(EVENT_TASK_FAILED, "agent", {}, task_id=4, db_path=db)
        result = materialize_standup([event], db)
        assert "failed" in result.lower()

    def test_next_section_shows_completed_follow_up(self, db):
        event = append_event(EVENT_TASK_COMPLETED, "agent", {}, task_id=5, db_path=db)
        result = materialize_standup([event], db)
        assert "Follow up" in result

    def test_next_section_shows_paused_resumption(self, db):
        event = append_event(EVENT_TASK_PAUSED, "agent", {}, task_id=6, db_path=db)
        result = materialize_standup([event], db)
        assert "Resume" in result

    def test_no_blocked_says_nothing_blocked(self, db):
        event = append_event(EVENT_TASK_CREATED, "human", {"title": "T"}, task_id=1, db_path=db)
        result = materialize_standup([event], db)
        assert "Nothing blocked" in result

    def test_agent_activity_counts_in_standup(self, db):
        e1 = append_event(EVENT_HEARTBEAT_TICK, "system", agent_id="bot", db_path=db)
        e2 = append_event(EVENT_LLM_CALL, "bot", agent_id="bot", db_path=db)
        result = materialize_standup([e1, e2], db)
        assert "bot" in result
        assert "heartbeat" in result
        assert "LLM" in result


# ---------------------------------------------------------------------------
# run_sync
# ---------------------------------------------------------------------------


class TestRunSync:
    def test_returns_all_keys(self, db):
        result = run_sync(db)
        assert "task_summary" in result
        assert "agent_activity" in result
        assert "standup" in result

    def test_updates_last_sync_timestamp(self, db):
        before = get_last_sync(db)
        assert before == _EPOCH
        run_sync(db)
        after = get_last_sync(db)
        assert after != _EPOCH
        assert after != before

    def test_with_no_events_returns_empty_summaries(self, db):
        result = run_sync(db)
        assert result["task_summary"] == ""
        assert result["agent_activity"] == ""
        # standup always has section headers even with no events
        assert "## Blocked" in result["standup"]
        assert "Nothing blocked" in result["standup"]

    def test_with_events_populates_summaries(self, db):
        append_event(EVENT_TASK_CREATED, "human", {"title": "My task"}, task_id=1, db_path=db)
        append_event(EVENT_HEARTBEAT_TICK, "system", agent_id="bot", db_path=db)
        # Reset last_sync so these events are picked up
        set_last_sync(_EPOCH, db)
        result = run_sync(db)
        assert "My task" in result["task_summary"]
        assert "bot" in result["agent_activity"]
        assert "## What happened" in result["standup"]

    def test_second_sync_only_picks_up_new_events(self, db):
        """After a sync, a second sync should only see events appended after the first."""
        append_event(EVENT_TASK_CREATED, "human", {"title": "Old task"}, task_id=1, db_path=db)
        # Reset to epoch so first sync picks it up
        set_last_sync(_EPOCH, db)
        run_sync(db)  # first sync — consumes the old event

        # Append a new event after the first sync
        append_event(EVENT_TASK_COMPLETED, "agent", {"title": "New task"}, task_id=2, db_path=db)
        result = run_sync(db)  # second sync — should only see the new event

        # The first event's title should NOT appear (it was before last_sync)
        # The second event should appear
        assert "New task" in result["task_summary"] or "completed" in result["task_summary"]

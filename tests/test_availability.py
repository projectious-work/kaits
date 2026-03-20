"""Tests for the agent availability state machine (BACK-078)."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from kaits.availability import (
    AVAILABLE,
    BUSY,
    EVENT_COOLDOWN_EXPIRED,
    EVENT_REST_EXPIRED,
    EVENT_TASK_ASSIGNED,
    EVENT_TASK_COMPLETED,
    EVENT_TASK_FAILED,
    RESTING,
    RETURNING,
    VALID_EVENTS,
    VALID_STATES,
    get_cooldown_pct,
    get_cooldown_remaining,
    should_rest,
    transition,
    update_availability,
)
from kaits.db import init_db, save_agent
from tests.conftest import make_agent

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_db(tmp_path, name: str = "avail.db") -> str:
    """Create a fresh DB and return its path string."""
    db = str(tmp_path / name)
    init_db(db)
    return db


def _save_test_agent(db: str, agent_name: str = "test-agent") -> None:
    """Persist a minimal agent to the DB."""
    agent = make_agent(name=agent_name)
    save_agent(agent, db)


def _insert_event(db: str, agent_id: str, event_type: str, ts: str) -> None:
    """Insert a synthetic event_log row."""
    conn = sqlite3.connect(db, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """INSERT INTO event_log (event_type, source, agent_id, task_id, payload, timestamp)
               VALUES (?, ?, ?, NULL, '{}', ?)""",
        (event_type, "system", agent_id, ts),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# State constants
# ---------------------------------------------------------------------------


class TestConstants:
    def test_valid_states_set(self) -> None:
        assert {"available", "busy", "returning", "resting"} == VALID_STATES

    def test_valid_events_set(self) -> None:
        assert {
            "task_assigned",
            "task_completed",
            "task_failed",
            "cooldown_expired",
            "rest_expired",
        } == VALID_EVENTS


# ---------------------------------------------------------------------------
# transition() — state machine core
# ---------------------------------------------------------------------------


class TestTransition:
    def test_available_task_assigned_becomes_busy(self) -> None:
        assert transition(AVAILABLE, EVENT_TASK_ASSIGNED) == BUSY

    def test_busy_task_completed_becomes_returning(self) -> None:
        assert transition(BUSY, EVENT_TASK_COMPLETED) == RETURNING

    def test_busy_task_failed_becomes_returning(self) -> None:
        assert transition(BUSY, EVENT_TASK_FAILED) == RETURNING

    def test_resting_rest_expired_becomes_available(self) -> None:
        assert transition(RESTING, EVENT_REST_EXPIRED) == AVAILABLE

    def test_returning_cooldown_expired_below_threshold_becomes_available(self) -> None:
        ctx = {"tasks_completed_last_hour": 0, "threshold": 3}
        assert transition(RETURNING, EVENT_COOLDOWN_EXPIRED, ctx) == AVAILABLE

    def test_returning_cooldown_expired_at_threshold_becomes_resting(self) -> None:
        ctx = {"tasks_completed_last_hour": 3, "threshold": 3}
        assert transition(RETURNING, EVENT_COOLDOWN_EXPIRED, ctx) == RESTING

    def test_returning_cooldown_expired_above_threshold_becomes_resting(self) -> None:
        ctx = {"tasks_completed_last_hour": 5, "threshold": 3}
        assert transition(RETURNING, EVENT_COOLDOWN_EXPIRED, ctx) == RESTING

    def test_returning_cooldown_expired_no_context_uses_settings_default(self) -> None:
        """Without explicit context, workload defaults to 0 → available."""
        result = transition(RETURNING, EVENT_COOLDOWN_EXPIRED)
        assert result == AVAILABLE

    def test_invalid_state_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid current state"):
            transition("unknown", EVENT_TASK_ASSIGNED)

    def test_invalid_event_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid event"):
            transition(AVAILABLE, "bogus_event")

    def test_invalid_transition_available_to_returning_raises(self) -> None:
        with pytest.raises(ValueError, match="No valid transition"):
            transition(AVAILABLE, EVENT_COOLDOWN_EXPIRED)

    def test_invalid_transition_available_to_rest_expired_raises(self) -> None:
        with pytest.raises(ValueError, match="No valid transition"):
            transition(AVAILABLE, EVENT_REST_EXPIRED)

    def test_invalid_transition_busy_to_task_assigned_raises(self) -> None:
        """Assigning a task to an already-busy agent is invalid."""
        with pytest.raises(ValueError, match="No valid transition"):
            transition(BUSY, EVENT_TASK_ASSIGNED)

    def test_invalid_transition_resting_to_task_assigned_raises(self) -> None:
        """Resting agents cannot be directly assigned."""
        with pytest.raises(ValueError, match="No valid transition"):
            transition(RESTING, EVENT_TASK_ASSIGNED)

    def test_invalid_transition_returning_to_task_assigned_raises(self) -> None:
        with pytest.raises(ValueError, match="No valid transition"):
            transition(RETURNING, EVENT_TASK_ASSIGNED)

    def test_threshold_boundary_zero_tasks_does_not_rest(self) -> None:
        ctx = {"tasks_completed_last_hour": 0, "threshold": 1}
        assert transition(RETURNING, EVENT_COOLDOWN_EXPIRED, ctx) == AVAILABLE

    def test_threshold_boundary_one_task_at_threshold_one_rests(self) -> None:
        ctx = {"tasks_completed_last_hour": 1, "threshold": 1}
        assert transition(RETURNING, EVENT_COOLDOWN_EXPIRED, ctx) == RESTING


# ---------------------------------------------------------------------------
# should_rest()
# ---------------------------------------------------------------------------


class TestShouldRest:
    def test_no_recent_tasks_returns_false(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "alpha")
        assert should_rest("alpha", db, threshold=3) is False

    def test_below_threshold_returns_false(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "beta")
        now_ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
        _insert_event(db, "beta", "task_completed", now_ts)
        _insert_event(db, "beta", "task_completed", now_ts)
        assert should_rest("beta", db, threshold=3) is False

    def test_at_threshold_returns_true(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "gamma")
        now_ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
        for _ in range(3):
            _insert_event(db, "gamma", "task_completed", now_ts)
        assert should_rest("gamma", db, threshold=3) is True

    def test_above_threshold_returns_true(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "delta")
        now_ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
        for _ in range(5):
            _insert_event(db, "delta", "task_completed", now_ts)
        assert should_rest("delta", db, threshold=3) is True

    def test_task_failed_counts_toward_threshold(self, tmp_path) -> None:
        """Both completed and failed tasks contribute to workload."""
        db = _make_db(tmp_path)
        _save_test_agent(db, "epsilon")
        now_ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
        _insert_event(db, "epsilon", "task_completed", now_ts)
        _insert_event(db, "epsilon", "task_failed", now_ts)
        _insert_event(db, "epsilon", "task_failed", now_ts)
        assert should_rest("epsilon", db, threshold=3) is True

    def test_old_tasks_outside_one_hour_window_ignored(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "zeta")
        old_ts = (datetime.now(UTC) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S")
        for _ in range(5):
            _insert_event(db, "zeta", "task_completed", old_ts)
        assert should_rest("zeta", db, threshold=3) is False

    def test_nonexistent_agent_returns_false(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        # No agent row — should not raise, just return False
        assert should_rest("no-such-agent", db, threshold=3) is False


# ---------------------------------------------------------------------------
# get_cooldown_remaining()
# ---------------------------------------------------------------------------


class TestGetCooldownRemaining:
    def test_available_agent_returns_zero(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "worker")
        assert get_cooldown_remaining("worker", db) == 0.0

    def test_nonexistent_agent_returns_zero(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        assert get_cooldown_remaining("ghost", db) == 0.0

    def test_returning_state_with_recent_completion_returns_positive(self, tmp_path, monkeypatch) -> None:
        """Returning agent with completion in the last 30s should have remaining cooldown."""
        db = _make_db(tmp_path)
        _save_test_agent(db, "runner")
        monkeypatch.setattr("kaits.availability.settings.agent_returning_duration_seconds", 30)

        # Set agent into returning state with completed_at = now
        now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        conn = sqlite3.connect(db)
        conn.execute(
            "UPDATE agents SET availability = 'returning', last_task_completed_at = ? WHERE name = ?",
            (now_iso, "runner"),
        )
        conn.commit()
        conn.close()

        remaining = get_cooldown_remaining("runner", db)
        assert remaining > 0.0
        assert remaining <= 30.0

    def test_resting_state_with_recent_completion_returns_positive(self, tmp_path, monkeypatch) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "rester")
        monkeypatch.setattr("kaits.availability.settings.agent_rest_duration_seconds", 300)

        now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        conn = sqlite3.connect(db)
        conn.execute(
            "UPDATE agents SET availability = 'resting', last_task_completed_at = ? WHERE name = ?",
            (now_iso, "rester"),
        )
        conn.commit()
        conn.close()

        remaining = get_cooldown_remaining("rester", db)
        assert remaining > 0.0
        assert remaining <= 300.0

    def test_expired_cooldown_returns_zero(self, tmp_path, monkeypatch) -> None:
        """If completed_at is older than the duration, remaining should be 0."""
        db = _make_db(tmp_path)
        _save_test_agent(db, "old-runner")
        monkeypatch.setattr("kaits.availability.settings.agent_returning_duration_seconds", 5)

        old_iso = (datetime.now(UTC) - timedelta(seconds=60)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        conn = sqlite3.connect(db)
        conn.execute(
            "UPDATE agents SET availability = 'returning', last_task_completed_at = ? WHERE name = ?",
            (old_iso, "old-runner"),
        )
        conn.commit()
        conn.close()

        remaining = get_cooldown_remaining("old-runner", db)
        assert remaining == 0.0


# ---------------------------------------------------------------------------
# update_availability()
# ---------------------------------------------------------------------------


class TestUpdateAvailability:
    def test_new_agent_defaults_to_available(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "fresh")
        conn = sqlite3.connect(db)
        row = conn.execute("SELECT availability FROM agents WHERE name = 'fresh'").fetchone()
        conn.close()
        assert row[0] == "available"

    def test_task_assigned_transitions_to_busy(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "worker-a")
        new_state = update_availability("worker-a", EVENT_TASK_ASSIGNED, db)
        assert new_state == BUSY

    def test_task_completed_transitions_busy_to_returning(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "worker-b")
        update_availability("worker-b", EVENT_TASK_ASSIGNED, db)
        new_state = update_availability("worker-b", EVENT_TASK_COMPLETED, db)
        assert new_state == RETURNING

    def test_task_completed_sets_last_task_completed_at(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "worker-c")
        update_availability("worker-c", EVENT_TASK_ASSIGNED, db)
        update_availability("worker-c", EVENT_TASK_COMPLETED, db)

        conn = sqlite3.connect(db)
        row = conn.execute("SELECT last_task_completed_at FROM agents WHERE name = 'worker-c'").fetchone()
        conn.close()
        assert row[0] is not None
        assert len(row[0]) > 10  # non-empty ISO timestamp

    def test_state_persisted_to_db(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "worker-d")
        update_availability("worker-d", EVENT_TASK_ASSIGNED, db)

        conn = sqlite3.connect(db)
        row = conn.execute("SELECT availability FROM agents WHERE name = 'worker-d'").fetchone()
        conn.close()
        assert row[0] == "busy"

    def test_invalid_transition_raises_value_error(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "worker-e")
        # available → cooldown_expired is invalid
        with pytest.raises(ValueError, match="No valid transition"):
            update_availability("worker-e", EVENT_COOLDOWN_EXPIRED, db)

    def test_rest_expired_returns_to_available(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "worker-f")
        # Manually set to resting
        conn = sqlite3.connect(db)
        conn.execute("UPDATE agents SET availability = 'resting' WHERE name = 'worker-f'")
        conn.commit()
        conn.close()

        new_state = update_availability("worker-f", EVENT_REST_EXPIRED, db)
        assert new_state == AVAILABLE

    def test_full_workflow_available_busy_returning_available(self, tmp_path) -> None:
        """Integration: available → busy → returning → available."""
        db = _make_db(tmp_path)
        _save_test_agent(db, "full-flow")

        assert update_availability("full-flow", EVENT_TASK_ASSIGNED, db) == BUSY
        assert update_availability("full-flow", EVENT_TASK_COMPLETED, db) == RETURNING
        # No recent tasks in DB → cooldown_expired → available
        new_state = update_availability("full-flow", EVENT_COOLDOWN_EXPIRED, db)
        assert new_state == AVAILABLE

    def test_full_workflow_heavy_workload_triggers_resting(self, tmp_path) -> None:
        """Integration: after threshold tasks, returning → resting."""
        db = _make_db(tmp_path)
        _save_test_agent(db, "heavy-worker")

        # Insert enough completed events to trigger rest
        now_ts = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
        for _ in range(3):
            _insert_event(db, "heavy-worker", "task_completed", now_ts)

        # Set to returning manually
        conn = sqlite3.connect(db)
        conn.execute("UPDATE agents SET availability = 'returning' WHERE name = 'heavy-worker'")
        conn.commit()
        conn.close()

        new_state = update_availability("heavy-worker", EVENT_COOLDOWN_EXPIRED, db)
        assert new_state == RESTING


# ---------------------------------------------------------------------------
# get_cooldown_pct()
# ---------------------------------------------------------------------------


class TestGetCooldownPct:
    def test_available_agent_returns_zero(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "pct-agent")
        assert get_cooldown_pct("pct-agent", db) == 0.0

    def test_nonexistent_returns_zero(self, tmp_path) -> None:
        db = _make_db(tmp_path)
        assert get_cooldown_pct("missing", db) == 0.0

    def test_returning_with_fresh_completion_near_one(self, tmp_path, monkeypatch) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "pct-runner")
        monkeypatch.setattr("kaits.availability.settings.agent_returning_duration_seconds", 30)

        now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        conn = sqlite3.connect(db)
        conn.execute(
            "UPDATE agents SET availability = 'returning', last_task_completed_at = ? WHERE name = ?",
            (now_iso, "pct-runner"),
        )
        conn.commit()
        conn.close()

        pct = get_cooldown_pct("pct-runner", db)
        assert 0.9 < pct <= 1.0

    def test_resting_with_half_elapsed_near_half(self, tmp_path, monkeypatch) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "pct-rester")
        monkeypatch.setattr("kaits.availability.settings.agent_rest_duration_seconds", 100)

        half_elapsed_iso = (datetime.now(UTC) - timedelta(seconds=50)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        conn = sqlite3.connect(db)
        conn.execute(
            "UPDATE agents SET availability = 'resting', last_task_completed_at = ? WHERE name = ?",
            (half_elapsed_iso, "pct-rester"),
        )
        conn.commit()
        conn.close()

        pct = get_cooldown_pct("pct-rester", db)
        assert 0.4 < pct < 0.6

    def test_expired_cooldown_returns_zero(self, tmp_path, monkeypatch) -> None:
        db = _make_db(tmp_path)
        _save_test_agent(db, "pct-expired")
        monkeypatch.setattr("kaits.availability.settings.agent_returning_duration_seconds", 5)

        old_iso = (datetime.now(UTC) - timedelta(seconds=60)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        conn = sqlite3.connect(db)
        conn.execute(
            "UPDATE agents SET availability = 'returning', last_task_completed_at = ? WHERE name = ?",
            (old_iso, "pct-expired"),
        )
        conn.commit()
        conn.close()

        assert get_cooldown_pct("pct-expired", db) == 0.0

"""Tests for the process watchdog agent (BACK-053)."""

from __future__ import annotations

import pytest

from kaits.db import init_db
from kaits.event_log import EVENT_TRIGGER_COMPLETED, EVENT_TRIGGER_FIRED, append_event
from kaits.watchdog import (
    WATCHDOG_AGENT_DEF,
    WATCHDOG_AGENT_NAME,
    evaluate_for_heartbeat,
    get_activation_summary,
    get_pending_activations,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _fire_trigger(trigger_name: str, db: str, process_ref: str = "proc.md") -> None:
    """Helper: append a trigger_fired event directly."""
    append_event(
        EVENT_TRIGGER_FIRED,
        source="human",
        payload={
            "trigger_name": trigger_name,
            "process_ref": process_ref,
            "activated_by": "human",
            "agent_name": "",
            "timestamp": "2026-03-17T10:00:00.000Z",
        },
        db_path=db,
    )


def _complete_trigger(trigger_name: str, db: str, activated_at: str = "2026-03-17T10:00:00.000Z") -> None:
    """Helper: append a trigger_completed event directly."""
    append_event(
        EVENT_TRIGGER_COMPLETED,
        source="process-watchdog",
        payload={
            "trigger_name": trigger_name,
            "activated_at": activated_at,
        },
        db_path=db,
    )


# ---------------------------------------------------------------------------
# WATCHDOG_AGENT_DEF
# ---------------------------------------------------------------------------


class TestWatchdogAgentDef:
    def test_has_correct_name(self):
        assert WATCHDOG_AGENT_DEF.name == WATCHDOG_AGENT_NAME

    def test_is_automation_class(self):
        assert WATCHDOG_AGENT_DEF.agent_class == "automation"

    def test_has_guided_autonomy(self):
        assert WATCHDOG_AGENT_DEF.autonomy == "guided"

    def test_has_senior_level(self):
        assert WATCHDOG_AGENT_DEF.level == "senior"

    def test_has_system_prompt(self):
        assert "Process Watchdog" in WATCHDOG_AGENT_DEF.system_prompt

    def test_has_traits(self):
        assert WATCHDOG_AGENT_DEF.traits != ""

    def test_has_guidelines(self):
        assert WATCHDOG_AGENT_DEF.guidelines != ""


# ---------------------------------------------------------------------------
# get_pending_activations
# ---------------------------------------------------------------------------


class TestGetPendingActivations:
    def test_returns_empty_when_no_activations(self, db):
        result = get_pending_activations(db)
        assert result == []

    def test_returns_fired_triggers(self, db):
        _fire_trigger("/release", db)
        result = get_pending_activations(db)
        assert len(result) == 1
        assert result[0]["trigger_name"] == "/release"

    def test_excludes_completed_triggers(self, db):
        _fire_trigger("/release", db)
        _complete_trigger("/release", db, activated_at="2026-03-17T10:00:00.000Z")
        result = get_pending_activations(db)
        # /release was fired with timestamp "2026-03-17T10:00:00.000Z" and completed with same activated_at
        # The key /release::2026-03-17T10:00:00.000Z should match and be excluded
        assert all(r.get("trigger_name") != "/release" for r in result)

    def test_returns_multiple_pending(self, db):
        _fire_trigger("/release", db)
        _fire_trigger("/quality-gate", db)
        result = get_pending_activations(db)
        assert len(result) == 2

    def test_only_completed_are_excluded(self, db):
        _fire_trigger("/release", db)
        _fire_trigger("/quality-gate", db)
        _complete_trigger("/release", db, activated_at="2026-03-17T10:00:00.000Z")
        result = get_pending_activations(db)
        names = [r["trigger_name"] for r in result]
        assert "/quality-gate" in names
        assert "/release" not in names


# ---------------------------------------------------------------------------
# get_activation_summary
# ---------------------------------------------------------------------------


class TestGetActivationSummary:
    def test_returns_no_pending_message_when_empty(self, db):
        summary = get_activation_summary(db)
        assert "No pending" in summary

    def test_returns_count_when_pending(self, db):
        _fire_trigger("/release", db)
        summary = get_activation_summary(db)
        assert "1" in summary

    def test_includes_trigger_names(self, db):
        _fire_trigger("/release", db)
        _fire_trigger("/quality-gate", db)
        summary = get_activation_summary(db)
        assert "/release" in summary or "/quality-gate" in summary

    def test_returns_string(self, db):
        summary = get_activation_summary(db)
        assert isinstance(summary, str)


# ---------------------------------------------------------------------------
# evaluate_for_heartbeat
# ---------------------------------------------------------------------------


class TestEvaluateForHeartbeat:
    async def test_returns_none_when_no_pending(self, db):
        result = await evaluate_for_heartbeat(WATCHDOG_AGENT_NAME, db)
        assert result is None

    async def test_returns_summary_when_pending(self, db):
        _fire_trigger("/release", db)
        result = await evaluate_for_heartbeat(WATCHDOG_AGENT_NAME, db)
        assert result is not None
        assert isinstance(result, str)
        assert len(result) > 0

    async def test_returns_none_when_all_completed(self, db):
        _fire_trigger("/release", db)
        _complete_trigger("/release", db, activated_at="2026-03-17T10:00:00.000Z")
        result = await evaluate_for_heartbeat(WATCHDOG_AGENT_NAME, db)
        assert result is None

"""Tests for the heartbeat scheduler (BACK-046, DEC-026)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from kaits.db import init_db
from kaits.event_log import (
    EVENT_HEARTBEAT_OK,
    EVENT_HEARTBEAT_TICK,
    count_events,
    load_events_by_agent,
)
from kaits.heartbeat import (
    DEFAULT_INTERVALS,
    HeartbeatConfig,
    HeartbeatScheduler,
    HeartbeatState,
    config_for_autonomy,
    execute_tick,
)


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _config(name: str = "test-agent", **kw) -> HeartbeatConfig:
    return HeartbeatConfig(agent_name=name, **kw)


def _state(name: str = "test-agent", **kw) -> HeartbeatState:
    return HeartbeatState(config=_config(name, **kw))


# ---------------------------------------------------------------------------
# HeartbeatConfig
# ---------------------------------------------------------------------------


class TestHeartbeatConfig:
    def test_defaults(self):
        cfg = HeartbeatConfig(agent_name="test")
        assert cfg.agent_name == "test"
        assert cfg.interval_seconds == 1800
        assert cfg.cost_cap_per_tick == 0.05
        assert cfg.active_hours is None
        assert cfg.enabled is True

    def test_custom_values(self):
        cfg = HeartbeatConfig(
            agent_name="monitor",
            interval_seconds=300,
            active_hours=(8, 18),
            cost_cap_per_tick=0.10,
        )
        assert cfg.interval_seconds == 300
        assert cfg.active_hours == (8, 18)


# ---------------------------------------------------------------------------
# execute_tick
# ---------------------------------------------------------------------------


class TestExecuteTick:
    async def test_tick_with_no_evaluate_fn_returns_ok(self, db):
        state = _state()
        result = await execute_tick(state, evaluate_fn=None, db_path=db)
        assert result == "ok"
        assert state.tick_count == 1
        assert state.ok_count == 1

    async def test_tick_logs_events(self, db):
        state = _state()
        await execute_tick(state, db_path=db)
        events = load_events_by_agent("test-agent", db)
        types = [e.event_type for e in events]
        assert EVENT_HEARTBEAT_TICK in types
        assert EVENT_HEARTBEAT_OK in types

    async def test_tick_with_action_returns_result(self, db):
        async def evaluate(agent_name, db_path):
            return "updated 3 tasks"

        state = _state()
        result = await execute_tick(state, evaluate_fn=evaluate, db_path=db)
        assert result == "updated 3 tasks"
        assert state.tick_count == 1
        assert state.ok_count == 0  # action was taken, not ok

    async def test_tick_with_none_evaluate_returns_ok(self, db):
        async def evaluate(agent_name, db_path):
            return None

        state = _state()
        result = await execute_tick(state, evaluate_fn=evaluate, db_path=db)
        assert result == "ok"
        assert state.ok_count == 1

    async def test_tick_respects_active_hours(self, db):
        now = datetime.now(UTC)
        # Set active hours to exclude current hour
        excluded_start = (now.hour + 2) % 24
        excluded_end = (now.hour + 4) % 24

        state = _state(active_hours=(excluded_start, excluded_end))
        result = await execute_tick(state, db_path=db)
        assert result == "skipped"
        assert state.tick_count == 0

    async def test_tick_expires_after_ttl(self, db):
        state = _state(max_ttl_seconds=1)
        # Backdate the start time
        state.started_at = datetime.now(UTC) - timedelta(seconds=10)
        result = await execute_tick(state, db_path=db)
        assert result == "expired"

    async def test_tick_handles_evaluate_exception(self, db):
        async def bad_evaluate(agent_name, db_path):
            raise RuntimeError("boom")

        state = _state()
        result = await execute_tick(state, evaluate_fn=bad_evaluate, db_path=db)
        assert result == "error"
        assert state.tick_count == 1

    async def test_multiple_ticks_increment_count(self, db):
        state = _state()
        await execute_tick(state, db_path=db)
        await execute_tick(state, db_path=db)
        await execute_tick(state, db_path=db)
        assert state.tick_count == 3
        assert state.ok_count == 3


# ---------------------------------------------------------------------------
# HeartbeatScheduler
# ---------------------------------------------------------------------------


class TestHeartbeatScheduler:
    def test_register_agent(self, db):
        scheduler = HeartbeatScheduler(db_path=db)
        scheduler.register(_config("agent-a"))
        assert scheduler.get_state("agent-a") is not None

    def test_unregister_agent(self, db):
        scheduler = HeartbeatScheduler(db_path=db)
        scheduler.register(_config("agent-a"))
        scheduler.unregister("agent-a")
        assert scheduler.get_state("agent-a") is None

    async def test_start_and_stop(self, db):
        scheduler = HeartbeatScheduler(db_path=db)
        scheduler.register(_config("agent-a", interval_seconds=3600))
        await scheduler.start()
        assert "agent-a" in scheduler.active_agents
        await scheduler.stop()
        # After stop, tasks should be cleared
        assert scheduler.active_agents == []

    async def test_tick_executes_on_start(self, db):
        """Verify that starting the scheduler executes at least one tick quickly."""
        scheduler = HeartbeatScheduler(db_path=db)
        scheduler.register(_config("ticker", interval_seconds=3600))
        await scheduler.start()
        # Give the loop a moment to execute the first tick
        await asyncio.sleep(0.1)
        await scheduler.stop()

        state = scheduler.get_state("ticker")
        assert state is not None
        assert state.tick_count >= 1

    async def test_evaluate_fn_called(self, db):
        call_log: list[str] = []

        async def tracker(agent_name, db_path):
            call_log.append(agent_name)
            return None

        scheduler = HeartbeatScheduler(db_path=db)
        scheduler.register(_config("tracked", interval_seconds=3600), evaluate_fn=tracker)
        await scheduler.start()
        await asyncio.sleep(0.1)
        await scheduler.stop()

        assert "tracked" in call_log


# ---------------------------------------------------------------------------
# config_for_autonomy
# ---------------------------------------------------------------------------


class TestConfigForAutonomy:
    def test_supervised(self):
        cfg = config_for_autonomy("agent", "supervised")
        assert cfg.interval_seconds == DEFAULT_INTERVALS["supervised"]

    def test_guided(self):
        cfg = config_for_autonomy("agent", "guided")
        assert cfg.interval_seconds == DEFAULT_INTERVALS["guided"]

    def test_autonomous(self):
        cfg = config_for_autonomy("agent", "autonomous")
        assert cfg.interval_seconds == DEFAULT_INTERVALS["autonomous"]

    def test_unknown_falls_back_to_guided(self):
        cfg = config_for_autonomy("agent", "unknown")
        assert cfg.interval_seconds == DEFAULT_INTERVALS["guided"]


# ---------------------------------------------------------------------------
# Event log integration
# ---------------------------------------------------------------------------


class TestHeartbeatEvents:
    async def test_tick_events_have_correct_structure(self, db):
        state = _state()
        await execute_tick(state, db_path=db)
        events = load_events_by_agent("test-agent", db)

        tick_events = [e for e in events if e.event_type == EVENT_HEARTBEAT_TICK]
        assert len(tick_events) == 1
        assert tick_events[0].payload["tick_number"] == 1
        assert tick_events[0].payload["interval"] == 1800

        ok_events = [e for e in events if e.event_type == EVENT_HEARTBEAT_OK]
        assert len(ok_events) == 1
        assert ok_events[0].payload["tick_number"] == 1

    async def test_event_counts(self, db):
        state = _state()
        for _ in range(5):
            await execute_tick(state, db_path=db)

        assert count_events(event_type=EVENT_HEARTBEAT_TICK, db_path=db) == 5
        assert count_events(event_type=EVENT_HEARTBEAT_OK, db_path=db) == 5

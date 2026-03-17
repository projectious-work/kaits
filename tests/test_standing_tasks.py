"""Tests for standing tasks — recurring duties for heartbeat agents (BACK-051)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from kaits.db import init_db
from kaits.event_log import EVENT_SYSTEM, load_events_by_agent
from kaits.heartbeat import HeartbeatConfig, HeartbeatState, execute_tick
from kaits.standing_tasks import (
    StandingTask,
    StandingTaskRegistry,
    execute_standing_tasks,
    health_check_handler,
    init_standing_tasks_table,
    load_standing_task_states,
    save_standing_task_state,
    stale_task_check_handler,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _noop_handler(result: str | None = None):
    async def handler(agent_name: str, db_path: str) -> str | None:
        return result

    return handler


def _raising_handler():
    async def handler(agent_name: str, db_path: str) -> str | None:
        raise RuntimeError("handler exploded")

    return handler


def _standing_task(
    name: str = "test-duty",
    interval_seconds: int = 3600,
    handler=None,
    last_run_at: str = "",
    enabled: bool = True,
) -> StandingTask:
    return StandingTask(
        name=name,
        description=f"Description for {name}",
        interval_seconds=interval_seconds,
        handler=handler or _noop_handler(),
        last_run_at=last_run_at,
        enabled=enabled,
    )


# ---------------------------------------------------------------------------
# StandingTask dataclass
# ---------------------------------------------------------------------------


class TestStandingTask:
    def test_create_with_required_fields(self):
        async def h(a, b):
            return None

        task = StandingTask(
            name="daily-standup",
            description="Generate standup summary",
            interval_seconds=86400,
            handler=h,
        )
        assert task.name == "daily-standup"
        assert task.interval_seconds == 86400
        assert task.last_run_at == ""
        assert task.enabled is True

    def test_create_with_all_fields(self):
        async def h(a, b):
            return "done"

        ts = "2026-03-17T08:00:00+00:00"
        task = StandingTask(
            name="health-check",
            description="Check health",
            interval_seconds=300,
            handler=h,
            last_run_at=ts,
            enabled=False,
        )
        assert task.last_run_at == ts
        assert task.enabled is False


# ---------------------------------------------------------------------------
# StandingTaskRegistry
# ---------------------------------------------------------------------------


class TestStandingTaskRegistry:
    def test_register_and_get_tasks(self):
        registry = StandingTaskRegistry()
        task = _standing_task()
        registry.register("agent-a", task)
        tasks = registry.get_tasks("agent-a")
        assert len(tasks) == 1
        assert tasks[0].name == "test-duty"

    def test_get_tasks_empty_for_unknown_agent(self):
        registry = StandingTaskRegistry()
        assert registry.get_tasks("nobody") == []

    def test_register_multiple_tasks(self):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty-1"))
        registry.register("agent-a", _standing_task("duty-2"))
        assert len(registry.get_tasks("agent-a")) == 2

    def test_register_replaces_existing_same_name(self):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty-1", interval_seconds=100))
        registry.register("agent-a", _standing_task("duty-1", interval_seconds=200))
        tasks = registry.get_tasks("agent-a")
        assert len(tasks) == 1
        assert tasks[0].interval_seconds == 200

    def test_unregister_removes_task(self):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty-1"))
        registry.register("agent-a", _standing_task("duty-2"))
        registry.unregister("agent-a", "duty-1")
        tasks = registry.get_tasks("agent-a")
        assert len(tasks) == 1
        assert tasks[0].name == "duty-2"

    def test_unregister_nonexistent_is_noop(self):
        registry = StandingTaskRegistry()
        # Should not raise
        registry.unregister("nobody", "no-task")

    def test_get_due_tasks_returns_never_run(self):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty", last_run_at=""))
        due = registry.get_due_tasks("agent-a")
        assert len(due) == 1

    def test_get_due_tasks_returns_elapsed_interval(self):
        registry = StandingTaskRegistry()
        old_ts = (datetime.now(UTC) - timedelta(seconds=7200)).isoformat()
        task = _standing_task("duty", interval_seconds=3600, last_run_at=old_ts)
        registry.register("agent-a", task)
        due = registry.get_due_tasks("agent-a")
        assert len(due) == 1

    def test_get_due_tasks_skips_recent(self):
        registry = StandingTaskRegistry()
        recent_ts = (datetime.now(UTC) - timedelta(seconds=60)).isoformat()
        task = _standing_task("duty", interval_seconds=3600, last_run_at=recent_ts)
        registry.register("agent-a", task)
        due = registry.get_due_tasks("agent-a")
        assert due == []

    def test_get_due_tasks_skips_disabled(self):
        registry = StandingTaskRegistry()
        task = _standing_task("duty", enabled=False, last_run_at="")
        registry.register("agent-a", task)
        due = registry.get_due_tasks("agent-a")
        assert due == []

    def test_get_due_tasks_empty_for_unknown_agent(self):
        registry = StandingTaskRegistry()
        assert registry.get_due_tasks("nobody") == []


# ---------------------------------------------------------------------------
# execute_standing_tasks
# ---------------------------------------------------------------------------


class TestExecuteStandingTasks:
    async def test_executes_due_tasks_and_returns_results(self, db):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty", handler=_noop_handler("done")))
        results = await execute_standing_tasks("agent-a", registry, db)
        assert results == ["done"]

    async def test_none_handler_result_not_in_results(self, db):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty", handler=_noop_handler(None)))
        results = await execute_standing_tasks("agent-a", registry, db)
        assert results == []

    async def test_updates_last_run_at(self, db):
        registry = StandingTaskRegistry()
        task = _standing_task("duty", handler=_noop_handler())
        registry.register("agent-a", task)
        before = datetime.now(UTC)
        await execute_standing_tasks("agent-a", registry, db)
        assert task.last_run_at != ""
        run_at = datetime.fromisoformat(task.last_run_at)
        assert run_at >= before

    async def test_skips_disabled_tasks(self, db):
        call_log: list[str] = []

        async def tracking(agent_name: str, db_path: str) -> str | None:
            call_log.append(agent_name)
            return "ran"

        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty", handler=tracking, enabled=False))
        results = await execute_standing_tasks("agent-a", registry, db)
        assert results == []
        assert call_log == []

    async def test_no_due_tasks_returns_empty(self, db):
        registry = StandingTaskRegistry()
        recent_ts = (datetime.now(UTC) - timedelta(seconds=10)).isoformat()
        registry.register("agent-a", _standing_task("duty", interval_seconds=3600, last_run_at=recent_ts))
        results = await execute_standing_tasks("agent-a", registry, db)
        assert results == []

    async def test_logs_system_event_per_task(self, db):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty", handler=_noop_handler("ok")))
        await execute_standing_tasks("agent-a", registry, db)
        events = load_events_by_agent("agent-a", db)
        system_events = [e for e in events if e.event_type == EVENT_SYSTEM]
        assert len(system_events) == 1
        assert system_events[0].payload["standing_task"] == "duty"
        assert system_events[0].payload["result"] == "ok"

    async def test_handler_exception_returns_error_string(self, db):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty", handler=_raising_handler()))
        results = await execute_standing_tasks("agent-a", registry, db)
        assert len(results) == 1
        assert "error" in results[0]
        assert "duty" in results[0]

    async def test_handler_exception_still_updates_last_run_at(self, db):
        registry = StandingTaskRegistry()
        task = _standing_task("duty", handler=_raising_handler())
        registry.register("agent-a", task)
        await execute_standing_tasks("agent-a", registry, db)
        assert task.last_run_at != ""

    async def test_multiple_tasks_all_executed(self, db):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty-1", handler=_noop_handler("r1")))
        registry.register("agent-a", _standing_task("duty-2", handler=_noop_handler("r2")))
        results = await execute_standing_tasks("agent-a", registry, db)
        assert set(results) == {"r1", "r2"}


# ---------------------------------------------------------------------------
# Built-in handlers
# ---------------------------------------------------------------------------


class TestHealthCheckHandler:
    async def test_returns_none_for_healthy_db(self, db):
        result = await health_check_handler("agent", db)
        assert result is None

    async def test_returns_error_for_missing_db(self, tmp_path):
        bad_path = str(tmp_path / "nonexistent.db")
        # DB file doesn't exist, table won't exist either
        result = await health_check_handler("agent", bad_path)
        # Should return an error string because event_log table doesn't exist
        assert result is not None
        assert "health check failed" in result

    async def test_returns_error_for_bad_path(self):
        # Completely invalid path
        result = await health_check_handler("agent", "/no/such/dir/x.db")
        assert result is not None
        assert "health check failed" in result


class TestStaleTaskCheckHandler:
    async def test_returns_none_when_no_stale_tasks(self, db):
        result = await stale_task_check_handler("agent", db)
        assert result is None

    async def test_finds_stale_executing_task(self, db, tmp_path):
        import sqlite3 as _sqlite3

        conn = _sqlite3.connect(db, check_same_thread=False)
        # Insert a task stuck in executing for >24h
        stale_time = (datetime.now(UTC) - timedelta(hours=25)).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute(
            """INSERT INTO tasks (title, goal, status, source, target, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("Stale task", "Do something", "executing", "human", "bot", stale_time, stale_time),
        )
        conn.commit()
        conn.close()

        result = await stale_task_check_handler("agent", db)
        assert result is not None
        assert "stale tasks found" in result
        assert "Stale task" in result

    async def test_ignores_recent_executing_task(self, db):
        import sqlite3 as _sqlite3

        conn = _sqlite3.connect(db, check_same_thread=False)
        recent_time = (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute(
            """INSERT INTO tasks (title, goal, status, source, target, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("Recent task", "Do something", "executing", "human", "bot", recent_time, recent_time),
        )
        conn.commit()
        conn.close()

        result = await stale_task_check_handler("agent", db)
        assert result is None


# ---------------------------------------------------------------------------
# DB persistence
# ---------------------------------------------------------------------------


class TestStandingTaskPersistence:
    def test_init_creates_table(self, db):
        # Table was created by init_db — just verify save/load works
        save_standing_task_state("agent-a", "duty-1", "2026-03-17T10:00:00+00:00", db)
        states = load_standing_task_states("agent-a", db)
        assert states["duty-1"] == "2026-03-17T10:00:00+00:00"

    def test_save_and_load_multiple(self, db):
        save_standing_task_state("agent-a", "duty-1", "2026-03-17T10:00:00+00:00", db)
        save_standing_task_state("agent-a", "duty-2", "2026-03-17T11:00:00+00:00", db)
        states = load_standing_task_states("agent-a", db)
        assert len(states) == 2
        assert states["duty-2"] == "2026-03-17T11:00:00+00:00"

    def test_save_overwrites_existing(self, db):
        save_standing_task_state("agent-a", "duty-1", "2026-03-17T10:00:00+00:00", db)
        save_standing_task_state("agent-a", "duty-1", "2026-03-17T12:00:00+00:00", db)
        states = load_standing_task_states("agent-a", db)
        assert states["duty-1"] == "2026-03-17T12:00:00+00:00"

    def test_load_empty_for_unknown_agent(self, db):
        states = load_standing_task_states("nobody", db)
        assert states == {}

    def test_agents_isolated(self, db):
        save_standing_task_state("agent-a", "duty-1", "2026-03-17T10:00:00+00:00", db)
        save_standing_task_state("agent-b", "duty-1", "2026-03-17T11:00:00+00:00", db)
        assert load_standing_task_states("agent-a", db)["duty-1"] == "2026-03-17T10:00:00+00:00"
        assert load_standing_task_states("agent-b", db)["duty-1"] == "2026-03-17T11:00:00+00:00"

    def test_init_standing_tasks_table_idempotent(self, db):
        # Calling twice should not raise
        init_standing_tasks_table(db)
        init_standing_tasks_table(db)

    async def test_execute_persists_state(self, db):
        registry = StandingTaskRegistry()
        registry.register("agent-a", _standing_task("duty", handler=_noop_handler("ok")))
        await execute_standing_tasks("agent-a", registry, db)
        states = load_standing_task_states("agent-a", db)
        assert "duty" in states
        assert states["duty"] != ""


# ---------------------------------------------------------------------------
# Integration: execute_tick with standing registry
# ---------------------------------------------------------------------------


class TestExecuteTickWithStandingRegistry:
    def _state(self, name: str = "test-agent", **kw) -> HeartbeatState:
        config = HeartbeatConfig(agent_name=name, **kw)
        return HeartbeatState(config=config)

    async def test_tick_with_no_standing_registry_still_ok(self, db):
        state = self._state()
        result = await execute_tick(state, db_path=db)
        assert result == "ok"

    async def test_tick_executes_due_standing_tasks(self, db):
        registry = StandingTaskRegistry()
        registry.register("test-agent", _standing_task("duty", handler=_noop_handler("ran")))

        state = self._state()
        result = await execute_tick(state, db_path=db, standing_registry=registry)
        assert "standing" in result
        assert "ran" in result

    async def test_tick_with_evaluate_fn_and_standing_tasks(self, db):
        async def evaluate(agent_name, db_path):
            return "evaluated"

        registry = StandingTaskRegistry()
        registry.register("test-agent", _standing_task("duty", handler=_noop_handler("ran")))

        state = self._state()
        result = await execute_tick(state, evaluate_fn=evaluate, db_path=db, standing_registry=registry)
        assert "evaluated" in result
        assert "standing" in result
        assert "ran" in result

    async def test_tick_ok_when_no_due_standing_tasks(self, db):
        registry = StandingTaskRegistry()
        recent_ts = (datetime.now(UTC) - timedelta(seconds=10)).isoformat()
        registry.register(
            "test-agent",
            _standing_task("duty", interval_seconds=3600, last_run_at=recent_ts),
        )

        state = self._state()
        result = await execute_tick(state, db_path=db, standing_registry=registry)
        assert result == "ok"
        assert state.ok_count == 1

    async def test_tick_ok_when_empty_registry(self, db):
        registry = StandingTaskRegistry()
        state = self._state()
        result = await execute_tick(state, db_path=db, standing_registry=registry)
        assert result == "ok"

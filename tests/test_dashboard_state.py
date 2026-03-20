"""Tests for DashboardState — KPIs, pipeline, activity feed, floor plan (BACK-060)."""

from __future__ import annotations

from kaits.agents import AgentDefinition
from kaits.db import init_db, save_agent, save_task
from kaits.event_log import (
    EVENT_HEARTBEAT_OK,
    EVENT_HEARTBEAT_TICK,
    EVENT_TASK_COMPLETED,
    EVENT_TASK_CREATED,
    append_event,
)
from kaits.state.dashboard import DashboardState, _agent_initials, _agent_room
from kaits.tasks import TaskDefinition


def _make_state(db_path: str = ":memory:") -> DashboardState:
    state = DashboardState()  # type: ignore[call-arg]
    state._db_path = db_path
    return state


async def _drain(gen: object) -> None:
    if hasattr(gen, "__anext__"):
        async for _ in gen:
            pass
    else:
        await gen


def _agent(**kw) -> AgentDefinition:
    defaults = {"name": "dev-1", "role": "Software Engineer", "goal": "Build"}
    defaults.update(kw)
    return AgentDefinition(**defaults)


def _task(**kw) -> TaskDefinition:
    defaults = {"title": "Test", "goal": "G", "source": "human"}
    defaults.update(kw)
    return TaskDefinition(**defaults)


# ---------------------------------------------------------------------------
# Helper function tests
# ---------------------------------------------------------------------------


class TestHelpers:
    def test_agent_initials_two_words(self):
        assert _agent_initials("dev-agent") == "DA"

    def test_agent_initials_single_word(self):
        assert _agent_initials("watchdog") == "WA"

    def test_agent_initials_hyphenated(self):
        assert _agent_initials("qa-lead") == "QL"

    def test_agent_room_developer(self):
        a = _agent(role="Software Engineer")
        assert _agent_room(a) == "dev_office"

    def test_agent_room_pm(self):
        a = _agent(role="Product Manager")
        assert _agent_room(a) == "pm_room"

    def test_agent_room_qa(self):
        a = _agent(role="QA Engineer")
        assert _agent_room(a) == "qa_lab"

    def test_agent_room_researcher(self):
        a = _agent(role="Research Analyst")
        assert _agent_room(a) == "library"

    def test_agent_room_watchdog(self):
        a = _agent(role="Watchdog Process Agent")
        assert _agent_room(a) == "server"

    def test_agent_room_unknown_fallback(self):
        a = _agent(role="Mysterious Being")
        assert _agent_room(a) == "break_room"

    def test_agent_room_department_exact_key(self):
        a = _agent(role="Something", department="qa_lab")
        assert _agent_room(a) == "qa_lab"

    def test_agent_room_department_keyword(self):
        a = _agent(role="Something", department="qa")
        assert _agent_room(a) == "qa_lab"

    def test_agent_room_department_overrides_role(self):
        a = _agent(role="Software Engineer", department="qa")
        assert _agent_room(a) == "qa_lab"

    def test_agent_room_empty_department_uses_role(self):
        a = _agent(role="Software Engineer", department="")
        assert _agent_room(a) == "dev_office"


# ---------------------------------------------------------------------------
# KPI tests
# ---------------------------------------------------------------------------


class TestKPIs:
    async def test_agent_count_empty(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_agent_count == "0"

    async def test_agent_count(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        save_agent(_agent(name="dev-2"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_agent_count == "2"

    async def test_active_tasks(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_task(status="executing"), db)
        save_task(_task(status="assigned"), db)
        save_task(_task(status="draft"), db)
        save_task(_task(status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_active_tasks == "2"

    async def test_needs_review(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_task(status="executing", requires_human_review=True), db)
        save_task(_task(status="completed", requires_human_review=True), db)
        save_task(_task(status="draft", requires_human_review=False), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_needs_review == "1"

    async def test_health_good_no_tasks(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_health == "good"
        assert state.kpi_health_label == "OK"
        assert state.kpi_health_color == "green"

    async def test_health_good(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        for i in range(10):
            save_task(_task(title=f"t{i}", status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_health == "good"

    async def test_health_warn(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        for i in range(8):
            save_task(_task(title=f"ok{i}", status="completed"), db)
        for i in range(2):
            save_task(_task(title=f"fail{i}", status="failed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_health == "warn"

    async def test_health_critical(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        for i in range(5):
            save_task(_task(title=f"ok{i}", status="completed"), db)
        for i in range(5):
            save_task(_task(title=f"fail{i}", status="failed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_health == "critical"


# ---------------------------------------------------------------------------
# Pipeline tests
# ---------------------------------------------------------------------------


class TestPipeline:
    async def test_draft_column(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_task(title="Draft1", status="draft"), db)
        save_task(_task(title="Active1", status="assigned"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.pipeline_draft) == 1
        assert state.pipeline_draft[0]["title"] == "Draft1"

    async def test_active_column_merges_ready_assigned(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_task(title="Ready", status="ready"), db)
        save_task(_task(title="Assigned", status="assigned"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.pipeline_active) == 2

    async def test_pipeline_max_8(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        for i in range(12):
            save_task(_task(title=f"D{i}", status="draft"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.pipeline_draft) == 8

    async def test_pipeline_counts(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_task(status="draft"), db)
        save_task(_task(status="draft"), db)
        save_task(_task(status="executing"), db)
        save_task(_task(status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        counts = state.pipeline_counts
        assert counts["draft"] == "2"
        assert counts["executing"] == "1"
        assert counts["done"] == "1"


# ---------------------------------------------------------------------------
# Activity feed tests
# ---------------------------------------------------------------------------


class TestActivityFeed:
    async def test_feed_empty(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.activity_feed == []

    async def test_feed_event_color(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        append_event(EVENT_TASK_COMPLETED, "dev-1", {"summary": "Done"}, db_path=db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.activity_feed) >= 1
        assert state.activity_feed[0]["color"] == "green"

    async def test_feed_skips_heartbeat_ok(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        append_event(EVENT_HEARTBEAT_OK, "system", db_path=db)
        append_event(EVENT_TASK_CREATED, "pm", {"title": "New"}, db_path=db)
        state = _make_state(db)
        await _drain(state.on_load())
        types = [e["event_type"] for e in state.activity_feed]
        assert "heartbeat ok" not in types
        assert "task created" in types


# ---------------------------------------------------------------------------
# Floor plan tests
# ---------------------------------------------------------------------------


class TestFloorPlan:
    async def test_agent_positions(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1", role="Software Engineer"), db)
        save_agent(_agent(name="pm-1", role="Product Manager"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        positions = state.agent_floor_positions
        assert len(positions) == 2
        rooms = {p["name"]: p["room"] for p in positions}
        assert rooms["dev-1"] == "dev_office"
        assert rooms["pm-1"] == "pm_room"

    async def test_agent_has_coordinates(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        pos = state.agent_floor_positions[0]
        assert "x" in pos
        assert "y" in pos
        assert int(pos["x"]) > 0
        assert int(pos["y"]) > 0

    async def test_agent_availability_in_position(self, tmp_path):
        """Agent floor position reflects availability field from DB (BACK-078)."""
        import sqlite3

        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        # Set agent to busy state directly in DB
        conn = sqlite3.connect(db)
        conn.execute("UPDATE agents SET availability = 'busy' WHERE name = 'dev-1'")
        conn.commit()
        conn.close()
        state = _make_state(db)
        await _drain(state.on_load())
        pos = state.agent_floor_positions[0]
        assert pos["availability"] == "busy"
        assert pos["color"] == "#2f9e44"

    async def test_idle_agent(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        pos = state.agent_floor_positions[0]
        assert pos["status"] == "idle"

    async def test_floor_rooms(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        rooms = state.floor_rooms
        assert len(rooms) == 8
        labels = {r["label"] for r in rooms}
        assert "DEV OFFICE" in labels
        assert "BREAK ROOM" in labels


# ---------------------------------------------------------------------------
# View mode toggle
# ---------------------------------------------------------------------------


class TestTriggerRunHistory:
    async def test_empty(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.trigger_run_history == []

    async def test_with_trigger_events(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        append_event("trigger_fired", "watchdog", {"trigger": "/release"}, db_path=db)
        append_event("trigger_completed", "watchdog", {"trigger": "/release"}, db_path=db)
        state = _make_state(db)
        await _drain(state.on_load())
        history = state.trigger_run_history
        assert len(history) == 2
        assert history[0]["status"] == "pass"  # completed is newest
        assert history[1]["status"] == "running"  # fired is older

    async def test_max_5_entries(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        for i in range(10):
            append_event("trigger_completed", "watchdog", {"trigger": f"/t{i}"}, db_path=db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.trigger_run_history) == 5

    async def test_failed_trigger(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        append_event("trigger_failed", "watchdog", {"trigger": "/deploy"}, db_path=db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.trigger_run_history[0]["status"] == "fail"


class TestSparklines:
    async def test_sparklines_empty(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        sparklines = state.kpi_sparklines
        assert "done" in sparklines
        assert "events" in sparklines

    async def test_sparklines_with_events(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        append_event(EVENT_TASK_COMPLETED, "dev-1", {"summary": "Done"}, db_path=db)
        state = _make_state(db)
        await _drain(state.on_load())
        sparklines = state.kpi_sparklines
        # Points should be a space-separated string of x,y pairs
        assert "," in sparklines["done"]

    async def test_sparklines_format(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        points = state.kpi_sparklines["done"]
        # Should have 7 points (7 days)
        assert len(points.split(" ")) == 7


class TestViewMode:
    def test_default_view_mode(self):
        state = _make_state()
        assert state.view_mode == "task_flow"

    def test_set_view_mode(self):
        state = _make_state()
        state.set_view_mode("office_view")
        assert state.view_mode == "office_view"


# ---------------------------------------------------------------------------
# Queue and event count
# ---------------------------------------------------------------------------


class TestQueueAndEvents:
    async def test_queue_depth(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_task(_task(status="draft"), db)
        save_task(_task(status="ready"), db)
        save_task(_task(status="executing"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.queue_depth == "2"

    async def test_heartbeat_ticks(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        for _ in range(5):
            append_event(EVENT_HEARTBEAT_TICK, "system", db_path=db)
        state = _make_state(db)
        await _drain(state.on_load())
        ticks = state.heartbeat_ticks
        assert len(ticks) == 5
        assert all(t["active"] == "true" for t in ticks)


# ---------------------------------------------------------------------------
# PixiJS data bridge (BACK-069)
# ---------------------------------------------------------------------------


class TestPixiJSDataBridge:
    import json as _json  # module-level import not available in class scope; use inline

    async def test_floor_rooms_json_is_valid(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.floor_rooms_json)
        assert isinstance(data, list)
        assert len(data) == 8

    async def test_floor_rooms_json_contains_expected_keys(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.floor_rooms_json)
        for room in data:
            assert "id" in room
            assert "label" in room
            assert "x" in room
            assert "y" in room
            assert "w" in room
            assert "h" in room

    async def test_floor_rooms_json_labels(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.floor_rooms_json)
        labels = {r["label"] for r in data}
        assert "DEV OFFICE" in labels
        assert "BREAK ROOM" in labels
        assert "SERVER ROOM" in labels

    async def test_agent_positions_json_empty(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.agent_floor_positions_json)
        assert isinstance(data, list)
        assert len(data) == 0

    async def test_agent_positions_json_is_valid(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.agent_floor_positions_json)
        assert isinstance(data, list)
        assert len(data) == 1
        assert "x" in data[0]
        assert "name" in data[0]

    async def test_agent_positions_json_required_keys(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.agent_floor_positions_json)
        agent = data[0]
        for key in ("name", "initials", "x", "y", "status", "color", "room"):
            assert key in agent, f"missing key: {key}"

    async def test_agent_positions_json_includes_availability_fields(self, tmp_path):
        """JSON output includes availability and cooldown_pct fields (BACK-078)."""
        import json
        import sqlite3

        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        # Set agent to busy availability
        conn = sqlite3.connect(db)
        conn.execute("UPDATE agents SET availability = 'busy' WHERE name = 'dev-1'")
        conn.commit()
        conn.close()
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.agent_floor_positions_json)
        assert data[0]["availability"] == "busy"
        assert "cooldown_pct" in data[0]

    async def test_agent_positions_json_idle_by_default(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="dev-1"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        data = json.loads(state.agent_floor_positions_json)
        assert data[0]["status"] == "idle"

    async def test_floor_rooms_json_matches_floor_rooms(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        # JSON var must be consistent with the list var
        assert json.loads(state.floor_rooms_json) == state.floor_rooms

    async def test_agent_positions_json_matches_positions(self, tmp_path):
        import json

        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_agent(name="pm-1", role="Product Manager"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert json.loads(state.agent_floor_positions_json) == state.agent_floor_positions

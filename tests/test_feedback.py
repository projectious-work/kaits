"""Tests for feedback thumbs — event logging and XP integration (BACK-064)."""

from __future__ import annotations

from kaits.agents import AgentDefinition
from kaits.db import init_db, load_agent_by_name, save_agent, save_task
from kaits.event_log import (
    EVENT_FEEDBACK_NEGATIVE,
    EVENT_FEEDBACK_POSITIVE,
    load_recent_events,
)
from kaits.state.tasks import TaskState
from kaits.tasks import TaskDefinition


def _make_state(db_path: str) -> TaskState:
    state = TaskState()  # type: ignore[call-arg]
    state._db_path = db_path
    return state


async def _drain(gen: object) -> None:
    if hasattr(gen, "__anext__"):
        async for _ in gen:
            pass
    else:
        await gen


class TestPositiveFeedback:
    async def test_logs_event(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(AgentDefinition(name="dev-1", role="R", goal="G"), db)
        task_id = save_task(TaskDefinition(title="T", goal="G", target="dev-1", status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        await _drain(state.submit_feedback([str(task_id), "positive"]))
        events = load_recent_events(10, db)
        feedback_events = [e for e in events if e.event_type == EVENT_FEEDBACK_POSITIVE]
        assert len(feedback_events) == 1
        assert feedback_events[0].payload["feedback"] == "positive"

    async def test_awards_xp(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(AgentDefinition(name="dev-1", role="R", goal="G", xp=0), db)
        task_id = save_task(TaskDefinition(title="T", goal="G", target="dev-1", status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        await _drain(state.submit_feedback([str(task_id), "positive"]))
        agent = load_agent_by_name("dev-1", db)
        assert agent is not None
        assert agent.xp > 0  # quality_bonus = 10

    async def test_no_xp_for_unassigned(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        task_id = save_task(TaskDefinition(title="T", goal="G", target="", status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        # Should not crash even with no target
        await _drain(state.submit_feedback([str(task_id), "positive"]))


class TestNegativeFeedback:
    async def test_logs_event(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(AgentDefinition(name="dev-1", role="R", goal="G"), db)
        task_id = save_task(TaskDefinition(title="T", goal="G", target="dev-1", status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        await _drain(state.submit_feedback([str(task_id), "negative"]))
        events = load_recent_events(10, db)
        feedback_events = [e for e in events if e.event_type == EVENT_FEEDBACK_NEGATIVE]
        assert len(feedback_events) == 1

    async def test_no_xp_penalty(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(AgentDefinition(name="dev-1", role="R", goal="G", xp=50), db)
        task_id = save_task(TaskDefinition(title="T", goal="G", target="dev-1", status="failed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        await _drain(state.submit_feedback([str(task_id), "negative"]))
        agent = load_agent_by_name("dev-1", db)
        assert agent is not None
        assert agent.xp == 50  # No penalty


class TestFeedbackEdgeCases:
    async def test_nonexistent_task(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        # Should not crash
        await _drain(state.submit_feedback(["9999", "positive"]))

    async def test_refreshes_timeline(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(AgentDefinition(name="dev-1", role="R", goal="G"), db)
        task_id = save_task(TaskDefinition(title="T", goal="G", target="dev-1", status="completed"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        state.selected_task_id = str(task_id)
        await _drain(state.submit_feedback([str(task_id), "positive"]))
        # Timeline should now include the feedback event
        event_types = [e["event_type"] for e in state.selected_task_events]
        assert "feedback_positive" in event_types

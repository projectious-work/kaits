"""Tests for BudgetState — cost KPIs and budget alerts (BACK-061)."""

from __future__ import annotations

from kaits.budget import BudgetCap, init_budget_tables, save_budget_cap
from kaits.db import init_db
from kaits.event_log import append_event
from kaits.state.budget import BudgetState


def _make_state(db_path: str = ":memory:") -> BudgetState:
    state = BudgetState()  # type: ignore[call-arg]
    state._db_path = db_path
    return state


async def _drain(gen: object) -> None:
    if hasattr(gen, "__anext__"):
        async for _ in gen:
            pass
    else:
        await gen


def _add_cost_event(db: str, agent: str = "dev-1", cost: float = 0.01):
    append_event(
        "llm_response",
        agent,
        {"model": "test", "input_tokens": 100, "output_tokens": 50, "cost_usd": cost},
        agent_id=agent,
        db_path=db,
    )


class TestBudgetKPIs:
    async def test_no_events(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_cost_today == "$0.0000"

    async def test_with_events(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, cost=0.05)
        _add_cost_event(db, cost=0.10)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_cost_today == "$0.15"
        assert state.kpi_cost_total == "$0.15"

    async def test_cost_format_small(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, cost=0.001)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.kpi_cost_today == "$0.0010"

    async def test_cost_by_agent_list(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, agent="dev-1", cost=0.10)
        _add_cost_event(db, agent="pm-1", cost=0.20)
        state = _make_state(db)
        await _drain(state.on_load())
        agents = state.cost_by_agent_list
        assert len(agents) == 2
        assert agents[0]["agent"] == "pm-1"  # highest cost first

    async def test_cost_trend(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, cost=0.05)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.cost_trend_list) >= 1


class TestBudgetAlerts:
    async def test_no_alerts(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.budget_alerts == []
        assert not state.has_alerts

    async def test_alerts_from_caps(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        init_budget_tables(db)
        for _ in range(10):
            _add_cost_event(db, cost=0.10)
        save_budget_cap(BudgetCap(scope_type="global", period="total", limit_usd=0.50), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.budget_alerts) == 1
        assert state.budget_alerts[0]["status"] == "critical"
        assert state.has_alerts

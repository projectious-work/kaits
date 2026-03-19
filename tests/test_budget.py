"""Tests for budget domain module — prices, caps, aggregation (BACK-061)."""

from __future__ import annotations

from kaits.budget import (
    BudgetCap,
    aggregate_costs,
    check_budget_alerts,
    cost_by_agent,
    cost_trend_daily,
    cost_usd,
    delete_budget_cap,
    init_budget_tables,
    load_budget_caps,
    make_llm_cost_payload,
    save_budget_cap,
)
from kaits.db import init_db
from kaits.event_log import append_event


# ---------------------------------------------------------------------------
# Price table
# ---------------------------------------------------------------------------


class TestPriceTable:
    def test_known_model(self):
        # Haiku: 0.80 input, 4.0 output per 1M tokens
        c = cost_usd("claude-haiku-4-5-20251001", 1_000_000, 1_000_000)
        assert abs(c - 4.80) < 0.001

    def test_unknown_model_uses_default(self):
        c = cost_usd("unknown-model-xyz", 1_000_000, 1_000_000)
        # default: 1.0 input, 4.0 output per 1M
        assert abs(c - 5.0) < 0.001

    def test_zero_tokens(self):
        assert cost_usd("claude-haiku-4-5-20251001", 0, 0) == 0.0

    def test_small_token_count(self):
        c = cost_usd("claude-haiku-4-5-20251001", 100, 50)
        assert c > 0
        assert c < 0.01


class TestMakeCostPayload:
    def test_contains_required_keys(self):
        p = make_llm_cost_payload("claude-haiku-4-5-20251001", 500, 200)
        assert "model" in p
        assert "input_tokens" in p
        assert "output_tokens" in p
        assert "cost_usd" in p
        assert p["model"] == "claude-haiku-4-5-20251001"
        assert p["input_tokens"] == 500
        assert p["output_tokens"] == 200

    def test_cost_matches_calculation(self):
        p = make_llm_cost_payload("claude-haiku-4-5-20251001", 1000, 500)
        expected = cost_usd("claude-haiku-4-5-20251001", 1000, 500)
        assert p["cost_usd"] == expected


# ---------------------------------------------------------------------------
# Budget cap CRUD
# ---------------------------------------------------------------------------


class TestBudgetCapCRUD:
    def test_save_and_load(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_budget_tables(db)
        cap = BudgetCap(scope_type="global", period="monthly", limit_usd=10.0)
        cap_id = save_budget_cap(cap, db)
        assert cap_id > 0
        caps = load_budget_caps(db)
        assert len(caps) == 1
        assert caps[0].limit_usd == 10.0
        assert caps[0].scope_type == "global"

    def test_upsert_updates_existing(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_budget_tables(db)
        cap1 = BudgetCap(scope_type="global", period="monthly", limit_usd=10.0)
        save_budget_cap(cap1, db)
        cap2 = BudgetCap(scope_type="global", period="monthly", limit_usd=20.0)
        save_budget_cap(cap2, db)
        caps = load_budget_caps(db)
        assert len(caps) == 1
        assert caps[0].limit_usd == 20.0

    def test_delete(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_budget_tables(db)
        cap = BudgetCap(scope_type="project", scope_id="kaits", period="daily", limit_usd=5.0)
        cap_id = save_budget_cap(cap, db)
        assert delete_budget_cap(cap_id, db)
        assert load_budget_caps(db) == []

    def test_delete_nonexistent(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_budget_tables(db)
        assert not delete_budget_cap(9999, db)

    def test_init_idempotent(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_budget_tables(db)
        init_budget_tables(db)  # should not raise


# ---------------------------------------------------------------------------
# Cost aggregation
# ---------------------------------------------------------------------------


def _add_cost_event(db: str, agent: str = "dev-1", cost: float = 0.01, model: str = "claude-haiku-4-5-20251001"):
    """Helper to add an llm_response event with cost payload."""
    append_event(
        "llm_response",
        agent,
        {"model": model, "input_tokens": 100, "output_tokens": 50, "cost_usd": cost},
        agent_id=agent,
        db_path=db,
    )


class TestAggregation:
    def test_no_events(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        result = aggregate_costs(db)
        assert result["total_usd"] == 0.0
        assert result["call_count"] == 0.0

    def test_single_event(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, cost=0.0142)
        result = aggregate_costs(db)
        assert abs(result["total_usd"] - 0.0142) < 0.0001
        assert result["call_count"] == 1.0

    def test_multiple_agents(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, agent="dev-1", cost=0.01)
        _add_cost_event(db, agent="dev-2", cost=0.02)
        _add_cost_event(db, agent="dev-1", cost=0.03)
        result = aggregate_costs(db)
        assert abs(result["total_usd"] - 0.06) < 0.0001

    def test_filter_by_agent(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, agent="dev-1", cost=0.01)
        _add_cost_event(db, agent="dev-2", cost=0.02)
        result = aggregate_costs(db, agent_id="dev-1")
        assert abs(result["total_usd"] - 0.01) < 0.0001

    def test_cost_by_agent(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, agent="dev-1", cost=0.01)
        _add_cost_event(db, agent="dev-1", cost=0.02)
        _add_cost_event(db, agent="pm-1", cost=0.05)
        by_agent = cost_by_agent(db)
        assert abs(by_agent["dev-1"] - 0.03) < 0.0001
        assert abs(by_agent["pm-1"] - 0.05) < 0.0001

    def test_cost_trend_daily(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        _add_cost_event(db, cost=0.01)
        _add_cost_event(db, cost=0.02)
        trend = cost_trend_daily(db, days=7)
        assert len(trend) >= 1
        # Today should have the sum
        total = sum(float(t["cost_usd"]) for t in trend)
        assert abs(total - 0.03) < 0.0001

    def test_events_without_cost_ignored(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        # Add event without cost_usd key
        append_event("llm_response", "dev-1", {"model": "test"}, db_path=db)
        _add_cost_event(db, cost=0.05)
        result = aggregate_costs(db)
        assert abs(result["total_usd"] - 0.05) < 0.0001


# ---------------------------------------------------------------------------
# Budget alerts
# ---------------------------------------------------------------------------


class TestBudgetAlerts:
    def test_no_caps(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        alerts = check_budget_alerts([], db)
        assert alerts == []

    def test_under_threshold(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        init_budget_tables(db)
        _add_cost_event(db, cost=0.01)
        cap = BudgetCap(scope_type="global", period="total", limit_usd=1.0, alert_pct=80)
        alerts = check_budget_alerts([cap], db)
        assert len(alerts) == 1
        assert alerts[0]["status"] == "ok"

    def test_warn_threshold(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        init_budget_tables(db)
        for _ in range(9):
            _add_cost_event(db, cost=0.10)  # 0.90 total
        cap = BudgetCap(scope_type="global", period="total", limit_usd=1.0, alert_pct=80)
        alerts = check_budget_alerts([cap], db)
        assert alerts[0]["status"] == "warn"

    def test_critical_over_limit(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        init_budget_tables(db)
        for _ in range(11):
            _add_cost_event(db, cost=0.10)  # 1.10 total
        cap = BudgetCap(scope_type="global", period="total", limit_usd=1.0)
        alerts = check_budget_alerts([cap], db)
        assert alerts[0]["status"] == "critical"
        assert int(alerts[0]["used_pct"]) >= 100

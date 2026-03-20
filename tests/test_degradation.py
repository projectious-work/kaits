"""Tests for the cascading degradation system (BACK-079)."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

from kaits.capabilities import CapabilityProfile, TaskRequirementProfile, suggest_agents
from kaits.db import init_db, save_agent
from kaits.degradation import (
    CRITICAL,
    DEGRADATION_LABELS,
    DEGRADATION_MULTIPLIERS,
    DEGRADED,
    HEALTHY,
    apply_degradation,
    check_auto_recovery,
    check_degradation,
    effective_capability,
    recover_agent,
    update_degradation,
)
from tests.conftest import make_agent

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_db(tmp_path: Path, name: str = "deg.db") -> str:
    """Create a fresh DB and return its path string."""
    db = str(tmp_path / name)
    init_db(db)
    return db


def _save_agent(db: str, agent_name: str = "test-agent", degradation_level: int = 0) -> None:
    """Persist a minimal agent with optional starting degradation level."""
    agent = make_agent(name=agent_name, degradation_level=degradation_level)
    save_agent(agent, db)


def _insert_failure(db: str, agent_id: str, ts: str) -> None:
    """Insert a synthetic task_failed event."""
    conn = sqlite3.connect(db, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """INSERT INTO event_log (event_type, source, agent_id, task_id, payload, timestamp)
               VALUES (?, ?, ?, NULL, '{}', ?)""",
        ("task_failed", "system", agent_id, ts),
    )
    conn.commit()
    conn.close()


def _recent_ts(hours_ago: float = 0) -> str:
    """Return an ISO timestamp N hours ago."""
    return (datetime.now(UTC) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%S")


def _old_ts(hours_ago: float = 25) -> str:
    """Return an ISO timestamp well outside the 24h window."""
    return (datetime.now(UTC) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%S")


# ---------------------------------------------------------------------------
# check_degradation
# ---------------------------------------------------------------------------


class TestCheckDegradation:
    def test_no_failures_returns_healthy(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        level = check_degradation("test-agent", db)
        assert level == HEALTHY

    def test_below_threshold_returns_healthy(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        # threshold default is 3; 2 failures → still HEALTHY
        for _ in range(2):
            _insert_failure(db, "test-agent", _recent_ts())
        assert check_degradation("test-agent", db) == HEALTHY

    def test_at_threshold_returns_degraded(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        for _ in range(3):
            _insert_failure(db, "test-agent", _recent_ts())
        assert check_degradation("test-agent", db) == DEGRADED

    def test_double_threshold_returns_critical(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        for _ in range(6):
            _insert_failure(db, "test-agent", _recent_ts())
        assert check_degradation("test-agent", db) == CRITICAL

    def test_old_failures_do_not_count(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        # Insert failures outside the 24h window
        for _ in range(6):
            _insert_failure(db, "test-agent", _old_ts(30))
        assert check_degradation("test-agent", db) == HEALTHY

    def test_only_recent_failures_count(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        # 4 old failures (outside 24h) + 2 recent
        for _ in range(4):
            _insert_failure(db, "test-agent", _old_ts(30))
        for _ in range(2):
            _insert_failure(db, "test-agent", _recent_ts())
        # 2 recent < threshold (3) → HEALTHY
        assert check_degradation("test-agent", db) == HEALTHY

    def test_unknown_agent_returns_healthy(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        # Agent never existed — no events, should return HEALTHY
        assert check_degradation("ghost-agent", db) == HEALTHY


# ---------------------------------------------------------------------------
# apply_degradation
# ---------------------------------------------------------------------------


class TestApplyDegradation:
    def test_healthy_multiplier_is_identity(self) -> None:
        profile = CapabilityProfile(quality=0.8, speed=0.7, reliability=0.9, breadth=0.6, efficiency=0.5)
        result = apply_degradation(profile, HEALTHY)
        assert result is profile  # same object (no-op)

    def test_degraded_applies_0_75_multiplier(self) -> None:
        profile = CapabilityProfile(quality=0.8, speed=0.8, reliability=0.8, breadth=0.8, efficiency=0.8)
        result = apply_degradation(profile, DEGRADED)
        assert abs(result.quality - 0.6) < 1e-9
        assert abs(result.speed - 0.6) < 1e-9
        assert abs(result.reliability - 0.6) < 1e-9

    def test_critical_applies_0_5_multiplier(self) -> None:
        profile = CapabilityProfile(quality=1.0, speed=1.0, reliability=1.0, breadth=1.0, efficiency=1.0)
        result = apply_degradation(profile, CRITICAL)
        for v in result.values():
            assert abs(v - 0.5) < 1e-9

    def test_all_dimensions_affected(self) -> None:
        profile = CapabilityProfile(quality=1.0, speed=0.9, reliability=0.8, breadth=0.7, efficiency=0.6)
        result = apply_degradation(profile, DEGRADED)
        expected = [v * 0.75 for v in [1.0, 0.9, 0.8, 0.7, 0.6]]
        for got, exp in zip(result.values(), expected, strict=False):
            assert abs(got - exp) < 1e-9

    def test_unknown_level_defaults_to_no_op(self) -> None:
        profile = CapabilityProfile(quality=0.9)
        result = apply_degradation(profile, 99)
        assert result is profile


# ---------------------------------------------------------------------------
# effective_capability
# ---------------------------------------------------------------------------


class TestEffectiveCapability:
    def test_healthy_agent_returns_full_scores(self, tmp_path: Path) -> None:
        import json

        db = _make_db(tmp_path)
        agent = make_agent(name="agent-a", capability_scores={"quality": 0.9, "speed": 0.8})
        save_agent(agent, db)
        # Ensure degradation_level = 0
        conn = sqlite3.connect(db)
        scores = json.dumps({"quality": 0.9, "speed": 0.8, "reliability": 0.7, "breadth": 0.6, "efficiency": 0.5})
        conn.execute("UPDATE agents SET capability_scores = ? WHERE name = 'agent-a'", (scores,))
        conn.commit()
        conn.close()

        profile = effective_capability("agent-a", db)
        assert abs(profile.quality - 0.9) < 1e-9

    def test_degraded_agent_scores_reduced(self, tmp_path: Path) -> None:
        import json

        db = _make_db(tmp_path)
        agent = make_agent(name="agent-b")
        save_agent(agent, db)
        # Set capability scores and degrade
        conn = sqlite3.connect(db)
        all_ones = json.dumps({"quality": 1.0, "speed": 1.0, "reliability": 1.0, "breadth": 1.0, "efficiency": 1.0})
        conn.execute(
            "UPDATE agents SET capability_scores = ?, degradation_level = ? WHERE name = 'agent-b'",
            (all_ones, DEGRADED),
        )
        conn.commit()
        conn.close()

        profile = effective_capability("agent-b", db)
        assert abs(profile.quality - 0.75) < 1e-9

    def test_missing_agent_returns_defaults(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        profile = effective_capability("nobody", db)
        # Should return neutral defaults (0.5 all)
        assert profile.quality == 0.5


# ---------------------------------------------------------------------------
# update_degradation
# ---------------------------------------------------------------------------


class TestUpdateDegradation:
    def test_persists_new_level(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        for _ in range(3):
            _insert_failure(db, "test-agent", _recent_ts())

        level = update_degradation("test-agent", db)
        assert level == DEGRADED

        # Verify it was written to the DB
        conn = sqlite3.connect(db)
        row = conn.execute("SELECT degradation_level FROM agents WHERE name = 'test-agent'").fetchone()
        conn.close()
        assert row[0] == DEGRADED

    def test_emits_degraded_event_on_level_increase(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        for _ in range(3):
            _insert_failure(db, "test-agent", _recent_ts())

        update_degradation("test-agent", db)

        conn = sqlite3.connect(db)
        row = conn.execute(
            "SELECT COUNT(*) FROM event_log WHERE event_type = 'agent_degraded' AND agent_id = 'test-agent'"
        ).fetchone()
        conn.close()
        assert row[0] == 1

    def test_no_event_when_level_unchanged(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=DEGRADED)
        for _ in range(3):
            _insert_failure(db, "test-agent", _recent_ts())

        update_degradation("test-agent", db)

        conn = sqlite3.connect(db)
        row = conn.execute(
            "SELECT COUNT(*) FROM event_log WHERE event_type = 'agent_degraded' AND agent_id = 'test-agent'"
        ).fetchone()
        conn.close()
        assert row[0] == 0

    def test_critical_forces_resting(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        for _ in range(6):
            _insert_failure(db, "test-agent", _recent_ts())

        level = update_degradation("test-agent", db)
        assert level == CRITICAL

        conn = sqlite3.connect(db)
        row = conn.execute("SELECT availability FROM agents WHERE name = 'test-agent'").fetchone()
        conn.close()
        assert row[0] == "resting"

    def test_returns_computed_level(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db)
        level = update_degradation("test-agent", db)
        assert level == HEALTHY


# ---------------------------------------------------------------------------
# recover_agent
# ---------------------------------------------------------------------------


class TestRecoverAgent:
    def test_resets_to_healthy(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=CRITICAL)

        level = recover_agent("test-agent", db)
        assert level == HEALTHY

        conn = sqlite3.connect(db)
        row = conn.execute("SELECT degradation_level FROM agents WHERE name = 'test-agent'").fetchone()
        conn.close()
        assert row[0] == HEALTHY

    def test_emits_recovered_event(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=DEGRADED)

        recover_agent("test-agent", db)

        conn = sqlite3.connect(db)
        row = conn.execute(
            "SELECT COUNT(*) FROM event_log WHERE event_type = 'agent_recovered' AND agent_id = 'test-agent'"
        ).fetchone()
        conn.close()
        assert row[0] == 1

    def test_no_event_when_already_healthy(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=HEALTHY)

        recover_agent("test-agent", db)

        conn = sqlite3.connect(db)
        row = conn.execute(
            "SELECT COUNT(*) FROM event_log WHERE event_type = 'agent_recovered' AND agent_id = 'test-agent'"
        ).fetchone()
        conn.close()
        assert row[0] == 0

    def test_returns_healthy_constant(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=CRITICAL)
        assert recover_agent("test-agent", db) == 0


# ---------------------------------------------------------------------------
# check_auto_recovery
# ---------------------------------------------------------------------------


class TestCheckAutoRecovery:
    def test_no_recovery_when_already_healthy(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=HEALTHY)
        assert check_auto_recovery("test-agent", db) is False

    def test_recovers_when_no_recent_failures(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=DEGRADED)
        # Only old failures — none within recovery_hours (6h)
        for _ in range(3):
            _insert_failure(db, "test-agent", _old_ts(hours_ago=10))

        assert check_auto_recovery("test-agent", db) is True

        conn = sqlite3.connect(db)
        row = conn.execute("SELECT degradation_level FROM agents WHERE name = 'test-agent'").fetchone()
        conn.close()
        assert row[0] == HEALTHY

    def test_no_recovery_when_recent_failures_exist(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=DEGRADED)
        _insert_failure(db, "test-agent", _recent_ts(hours_ago=1))

        assert check_auto_recovery("test-agent", db) is False

    def test_emits_recovered_event_on_auto_recovery(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        _save_agent(db, degradation_level=DEGRADED)

        check_auto_recovery("test-agent", db)

        conn = sqlite3.connect(db)
        row = conn.execute(
            "SELECT COUNT(*) FROM event_log WHERE event_type = 'agent_recovered' AND agent_id = 'test-agent'"
        ).fetchone()
        conn.close()
        assert row[0] == 1


# ---------------------------------------------------------------------------
# suggest_agents integration
# ---------------------------------------------------------------------------


class TestSuggestAgentsWithDegradation:
    def test_degraded_agent_ranks_lower(self, tmp_path: Path) -> None:
        import json

        db = _make_db(tmp_path)

        all_ones = json.dumps({"quality": 1.0, "speed": 1.0, "reliability": 1.0, "breadth": 1.0, "efficiency": 1.0})
        # Two agents, identical base scores
        for name, deg in [("agent-healthy", HEALTHY), ("agent-degraded", DEGRADED)]:
            agent = make_agent(name=name)
            save_agent(agent, db)
            conn = sqlite3.connect(db)
            conn.execute(
                "UPDATE agents SET capability_scores = ?, degradation_level = ? WHERE name = ?",
                (all_ones, deg, name),
            )
            conn.commit()
            conn.close()

        task_req = TaskRequirementProfile(quality=0.8, speed=0.8, reliability=0.8, breadth=0.8, efficiency=0.8)
        results = suggest_agents(task_req, db, apply_degradation_effects=True)
        names = [r[0] for r in results]
        assert names.index("agent-healthy") < names.index("agent-degraded")

    def test_degradation_effects_disabled(self, tmp_path: Path) -> None:
        import json

        db = _make_db(tmp_path)

        all_ones = json.dumps({"quality": 1.0, "speed": 1.0, "reliability": 1.0, "breadth": 1.0, "efficiency": 1.0})
        for name, deg in [("agent-healthy", HEALTHY), ("agent-degraded", CRITICAL)]:
            agent = make_agent(name=name)
            save_agent(agent, db)
            conn = sqlite3.connect(db)
            conn.execute(
                "UPDATE agents SET capability_scores = ?, degradation_level = ? WHERE name = ?",
                (all_ones, deg, name),
            )
            conn.commit()
            conn.close()

        task_req = TaskRequirementProfile(quality=0.5)
        results = suggest_agents(task_req, db, apply_degradation_effects=False)
        # With degradation disabled both agents should have equal scores
        scores = {r[0]: r[1] for r in results}
        assert abs(scores["agent-healthy"] - scores["agent-degraded"]) < 1e-9

    def test_no_agents_returns_empty(self, tmp_path: Path) -> None:
        db = _make_db(tmp_path)
        task_req = TaskRequirementProfile(quality=0.5)
        assert suggest_agents(task_req, db) == []


# ---------------------------------------------------------------------------
# Constants and labels
# ---------------------------------------------------------------------------


class TestDegradationConstants:
    def test_labels_cover_all_levels(self) -> None:
        assert set(DEGRADATION_LABELS.keys()) == {HEALTHY, DEGRADED, CRITICAL}

    def test_multipliers_cover_all_levels(self) -> None:
        assert set(DEGRADATION_MULTIPLIERS.keys()) == {HEALTHY, DEGRADED, CRITICAL}

    def test_healthy_multiplier_is_1(self) -> None:
        assert DEGRADATION_MULTIPLIERS[HEALTHY] == 1.0

    def test_critical_multiplier_less_than_degraded(self) -> None:
        assert DEGRADATION_MULTIPLIERS[CRITICAL] < DEGRADATION_MULTIPLIERS[DEGRADED]

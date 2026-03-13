"""Tests for the XP/leveling engine."""

from __future__ import annotations

from kaits.agents import AgentDefinition
from kaits.progression import (
    award_xp,
    check_gate_violations,
    check_promotion,
    level_index,
    progression_summary,
    xp_for_action,
    xp_for_next_level,
    xp_progress,
)


def _agent(**overrides: object) -> AgentDefinition:
    defaults = {"name": "test", "role": "R", "goal": "G"}
    defaults.update(overrides)
    return AgentDefinition(**defaults)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Level basics
# ---------------------------------------------------------------------------


class TestLevelIndex:
    def test_known_levels(self):
        assert level_index("junior") == 0
        assert level_index("mid") == 1
        assert level_index("senior") == 2
        assert level_index("principal") == 3

    def test_unknown_defaults_to_zero(self):
        assert level_index("invalid") == 0


# ---------------------------------------------------------------------------
# XP thresholds
# ---------------------------------------------------------------------------


class TestXPForNextLevel:
    def test_junior_needs_100(self):
        agent = _agent(level="junior", xp=0)
        assert xp_for_next_level(agent) == 100

    def test_mid_needs_500(self):
        agent = _agent(level="mid", xp=100)
        assert xp_for_next_level(agent) == 500

    def test_senior_needs_2000(self):
        agent = _agent(level="senior", xp=500)
        assert xp_for_next_level(agent) == 2000

    def test_principal_returns_none(self):
        agent = _agent(level="principal", xp=5000)
        assert xp_for_next_level(agent) is None


class TestXPProgress:
    def test_zero_xp_junior(self):
        agent = _agent(level="junior", xp=0)
        assert xp_progress(agent) == 0.0

    def test_halfway_junior(self):
        agent = _agent(level="junior", xp=50)
        assert abs(xp_progress(agent) - 0.5) < 0.01

    def test_at_threshold(self):
        agent = _agent(level="junior", xp=100)
        assert xp_progress(agent) == 1.0

    def test_principal_always_full(self):
        agent = _agent(level="principal", xp=9999)
        assert xp_progress(agent) == 1.0

    def test_mid_progress(self):
        # mid: 100 → 500, so 300 xp = 50% through
        agent = _agent(level="mid", xp=300)
        assert abs(xp_progress(agent) - 0.5) < 0.01


# ---------------------------------------------------------------------------
# Promotion
# ---------------------------------------------------------------------------


class TestCheckPromotion:
    def test_no_promotion_below_threshold(self):
        agent = _agent(level="junior", xp=50)
        assert check_promotion(agent) is None

    def test_promotes_at_threshold(self):
        agent = _agent(level="junior", xp=100)
        assert check_promotion(agent) == "mid"

    def test_multi_level_jump(self):
        agent = _agent(level="junior", xp=2000)
        assert check_promotion(agent) == "principal"

    def test_no_promotion_at_max(self):
        agent = _agent(level="principal", xp=99999)
        assert check_promotion(agent) is None


class TestAwardXP:
    def test_awards_and_promotes(self):
        agent = _agent(level="junior", xp=95)
        updated, new_level = award_xp(agent, 10)
        assert updated.xp == 105
        assert new_level == "mid"
        assert updated.level == "mid"

    def test_awards_without_promotion(self):
        agent = _agent(level="junior", xp=0)
        updated, new_level = award_xp(agent, 5)
        assert updated.xp == 5
        assert new_level is None
        assert updated.level == "junior"

    def test_zero_amount_no_change(self):
        agent = _agent(level="junior", xp=10)
        updated, new_level = award_xp(agent, 0)
        assert updated.xp == 10
        assert new_level is None

    def test_negative_amount_no_change(self):
        agent = _agent(level="junior", xp=10)
        updated, new_level = award_xp(agent, -5)
        assert updated.xp == 10
        assert new_level is None


# ---------------------------------------------------------------------------
# Stat gating
# ---------------------------------------------------------------------------


class TestGateViolations:
    def test_junior_valid(self):
        agent = _agent(
            level="junior",
            tools=["a", "b"],
            autonomy="supervised",
            model_name="claude-haiku-4-5-20251001",
        )
        assert check_gate_violations(agent) == []

    def test_junior_too_many_tools(self):
        agent = _agent(level="junior", tools=["a", "b", "c", "d"])
        violations = check_gate_violations(agent)
        assert any("tools" in v for v in violations)

    def test_junior_wrong_autonomy(self):
        agent = _agent(level="junior", autonomy="autonomous")
        violations = check_gate_violations(agent)
        assert any("autonomy" in v for v in violations)

    def test_junior_wrong_model(self):
        agent = _agent(level="junior", model_name="claude-opus-4-20250514")
        violations = check_gate_violations(agent)
        assert any("model" in v for v in violations)

    def test_principal_allows_everything(self):
        agent = _agent(
            level="principal",
            tools=list(range(50)),
            autonomy="autonomous",
            model_name="anything-goes",
        )
        assert check_gate_violations(agent) == []

    def test_mid_allows_guided(self):
        agent = _agent(level="mid", autonomy="guided", model_name="claude-sonnet-4-20250514")
        assert check_gate_violations(agent) == []

    def test_mid_rejects_autonomous(self):
        agent = _agent(level="mid", autonomy="autonomous")
        violations = check_gate_violations(agent)
        assert any("autonomy" in v for v in violations)


# ---------------------------------------------------------------------------
# Rewards and summary
# ---------------------------------------------------------------------------


class TestXPRewards:
    def test_known_action(self):
        assert xp_for_action("message_completed") == 5

    def test_unknown_action(self):
        assert xp_for_action("nonexistent") == 0


class TestProgressionSummary:
    def test_junior_summary(self):
        agent = _agent(level="junior", xp=50)
        s = progression_summary(agent)
        assert s["level"] == "junior"
        assert s["xp"] == 50
        assert s["xp_next"] == 100
        assert s["progress"] == 50
        assert s["max_tools"] == 3

    def test_principal_summary(self):
        agent = _agent(level="principal", xp=9999)
        s = progression_summary(agent)
        assert s["xp_next"] == "MAX"
        assert s["progress"] == 100

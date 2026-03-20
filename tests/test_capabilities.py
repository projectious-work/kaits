"""Tests for kaits/capabilities.py — BACK-075 agent capability profiles."""

from __future__ import annotations

import json
import math
import sqlite3

import pytest

from kaits.capabilities import (
    _DEFAULT_SCORE,
    _TOTAL_CATEGORIES,
    CapabilityProfile,
    TaskRequirementProfile,
    compute_capability_scores,
    fit_score,
    infer_task_requirements,
    suggest_agents,
)
from kaits.tasks import TaskDefinition

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_db(tmp_path) -> str:
    """Return path to a minimal test DB with event_log and agents tables."""
    db_path = str(tmp_path / "test.db")
    conn = sqlite3.connect(db_path)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS event_log (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            event_type TEXT    NOT NULL,
            source     TEXT    NOT NULL,
            agent_id   TEXT    NOT NULL DEFAULT '',
            task_id    INTEGER,
            payload    TEXT    NOT NULL DEFAULT '{}'
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS agents (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            name             TEXT    NOT NULL UNIQUE,
            capability_scores TEXT   NOT NULL DEFAULT '{}'
        )"""
    )
    conn.commit()
    conn.close()
    return db_path


def _insert_event(db_path: str, agent_id: str, event_type: str, task_id=None, payload=None, timestamp=None) -> None:
    conn = sqlite3.connect(db_path)
    ts = timestamp or "2026-01-01T10:00:00.000Z"
    conn.execute(
        "INSERT INTO event_log (timestamp, event_type, source, agent_id, task_id, payload) VALUES (?, ?, ?, ?, ?, ?)",
        (ts, event_type, agent_id, agent_id, task_id, json.dumps(payload or {})),
    )
    conn.commit()
    conn.close()


def _insert_agent(db_path: str, name: str, scores: dict | None = None) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT OR REPLACE INTO agents (name, capability_scores) VALUES (?, ?)",
        (name, json.dumps(scores or {})),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CapabilityProfile — creation
# ---------------------------------------------------------------------------


def test_capability_profile_default_values():
    p = CapabilityProfile()
    assert p.quality == _DEFAULT_SCORE
    assert p.speed == _DEFAULT_SCORE
    assert p.reliability == _DEFAULT_SCORE
    assert p.breadth == _DEFAULT_SCORE
    assert p.efficiency == _DEFAULT_SCORE


def test_capability_profile_explicit_values():
    p = CapabilityProfile(quality=0.8, speed=0.6, reliability=0.9, breadth=0.3, efficiency=0.7)
    assert p.quality == 0.8
    assert p.speed == 0.6
    assert p.reliability == 0.9
    assert p.breadth == 0.3
    assert p.efficiency == 0.7


def test_capability_profile_dimensions():
    dims = CapabilityProfile.dimensions()
    assert dims == ["quality", "speed", "reliability", "breadth", "efficiency"]


def test_capability_profile_values():
    p = CapabilityProfile(quality=0.1, speed=0.2, reliability=0.3, breadth=0.4, efficiency=0.5)
    assert p.values() == [0.1, 0.2, 0.3, 0.4, 0.5]


def test_capability_profile_to_dict():
    p = CapabilityProfile(quality=0.8, speed=0.6, reliability=0.9, breadth=0.3, efficiency=0.7)
    d = p.to_dict()
    assert d == {"quality": 0.8, "speed": 0.6, "reliability": 0.9, "breadth": 0.3, "efficiency": 0.7}


def test_capability_profile_from_dict():
    d = {"quality": 0.8, "speed": 0.6, "reliability": 0.9, "breadth": 0.3, "efficiency": 0.7}
    p = CapabilityProfile.from_dict(d)
    assert p.quality == 0.8
    assert p.speed == 0.6


def test_capability_profile_from_dict_missing_keys():
    p = CapabilityProfile.from_dict({"quality": 0.9})
    assert p.quality == 0.9
    assert p.speed == _DEFAULT_SCORE
    assert p.reliability == _DEFAULT_SCORE


def test_capability_profile_from_dict_empty():
    p = CapabilityProfile.from_dict({})
    assert p.quality == _DEFAULT_SCORE
    assert p.efficiency == _DEFAULT_SCORE


def test_capability_profile_area_all_zero():
    p = CapabilityProfile(quality=0, speed=0, reliability=0, breadth=0, efficiency=0)
    assert p.area() == 0.0


def test_capability_profile_area_all_one():
    p = CapabilityProfile(quality=1, speed=1, reliability=1, breadth=1, efficiency=1)
    # Regular pentagon with unit radii: area = (5/2) * sin(2π/5)
    expected = 0.5 * 5 * math.sin(2 * math.pi / 5)
    assert abs(p.area() - expected) < 1e-9


def test_capability_profile_area_positive():
    p = CapabilityProfile(quality=0.8, speed=0.6, reliability=0.9, breadth=0.3, efficiency=0.7)
    assert p.area() > 0


# ---------------------------------------------------------------------------
# TaskRequirementProfile — creation
# ---------------------------------------------------------------------------


def test_task_requirement_profile_default_values():
    r = TaskRequirementProfile()
    assert r.quality == 0.0
    assert r.speed == 0.0
    assert r.reliability == 0.0
    assert r.breadth == 0.0
    assert r.efficiency == 0.0


def test_task_requirement_profile_explicit_values():
    r = TaskRequirementProfile(quality=0.9, speed=0.5)
    assert r.quality == 0.9
    assert r.speed == 0.5
    assert r.reliability == 0.0


def test_task_requirement_profile_dimensions():
    assert TaskRequirementProfile.dimensions() == ["quality", "speed", "reliability", "breadth", "efficiency"]


def test_task_requirement_profile_values():
    r = TaskRequirementProfile(quality=0.1, speed=0.2, reliability=0.3, breadth=0.4, efficiency=0.5)
    assert r.values() == [0.1, 0.2, 0.3, 0.4, 0.5]


def test_task_requirement_profile_to_dict():
    r = TaskRequirementProfile(quality=0.9, speed=0.5, reliability=0.8, breadth=0.2, efficiency=0.6)
    d = r.to_dict()
    assert d["quality"] == 0.9
    assert d["speed"] == 0.5


def test_task_requirement_profile_from_dict():
    r = TaskRequirementProfile.from_dict({"quality": 0.9, "breadth": 0.4})
    assert r.quality == 0.9
    assert r.breadth == 0.4
    assert r.speed == 0.0  # missing → default 0.0


def test_task_requirement_profile_area_zero_requirements():
    r = TaskRequirementProfile()
    assert r.area() == 0.0


# ---------------------------------------------------------------------------
# fit_score
# ---------------------------------------------------------------------------


def test_fit_score_perfect_match():
    agent = CapabilityProfile(quality=0.8, speed=0.8, reliability=0.8, breadth=0.8, efficiency=0.8)
    task = TaskRequirementProfile(quality=0.8, speed=0.8, reliability=0.8, breadth=0.8, efficiency=0.8)
    assert fit_score(agent, task) == pytest.approx(1.0)


def test_fit_score_agent_exceeds_requirements():
    agent = CapabilityProfile(quality=1.0, speed=1.0, reliability=1.0, breadth=1.0, efficiency=1.0)
    task = TaskRequirementProfile(quality=0.5, speed=0.5, reliability=0.5, breadth=0.5, efficiency=0.5)
    assert fit_score(agent, task) == pytest.approx(1.0)


def test_fit_score_partial_match():
    agent = CapabilityProfile(quality=0.5, speed=0.5, reliability=0.5, breadth=0.5, efficiency=0.5)
    task = TaskRequirementProfile(quality=1.0, speed=1.0, reliability=1.0, breadth=1.0, efficiency=1.0)
    assert fit_score(agent, task) == pytest.approx(0.5)


def test_fit_score_zero_agent():
    agent = CapabilityProfile(quality=0.0, speed=0.0, reliability=0.0, breadth=0.0, efficiency=0.0)
    task = TaskRequirementProfile(quality=1.0, speed=1.0, reliability=1.0, breadth=1.0, efficiency=1.0)
    assert fit_score(agent, task) == pytest.approx(0.0)


def test_fit_score_zero_requirements():
    agent = CapabilityProfile(quality=0.0, speed=0.0, reliability=0.0, breadth=0.0, efficiency=0.0)
    task = TaskRequirementProfile()  # all zeros
    # No requirements → all dimensions pass automatically
    assert fit_score(agent, task) == pytest.approx(1.0)


def test_fit_score_asymmetric():
    agent = CapabilityProfile(quality=1.0, speed=0.0, reliability=1.0, breadth=0.0, efficiency=1.0)
    task = TaskRequirementProfile(quality=1.0, speed=1.0, reliability=1.0, breadth=0.0, efficiency=1.0)
    # quality=1.0, speed=0.0/1.0=0.0, reliability=1.0, breadth=1.0 (no req), efficiency=1.0
    expected = (1.0 + 0.0 + 1.0 + 1.0 + 1.0) / 5.0
    assert fit_score(agent, task) == pytest.approx(expected)


def test_fit_score_mixed_requirements():
    agent = CapabilityProfile(quality=0.7, speed=0.3, reliability=0.9, breadth=0.5, efficiency=0.6)
    task = TaskRequirementProfile(quality=0.8, speed=0.5, reliability=0.7, breadth=0.0, efficiency=0.8)
    # quality: min(0.7, 0.8)/0.8 = 0.7/0.8 = 0.875
    # speed: min(0.3, 0.5)/0.5 = 0.3/0.5 = 0.6
    # reliability: min(0.9, 0.7)/0.7 = 0.7/0.7 = 1.0
    # breadth: req=0.0 → 1.0
    # efficiency: min(0.6, 0.8)/0.8 = 0.6/0.8 = 0.75
    expected = (0.875 + 0.6 + 1.0 + 1.0 + 0.75) / 5.0
    assert fit_score(agent, task) == pytest.approx(expected, abs=1e-6)


def test_fit_score_returns_in_range():
    agent = CapabilityProfile(quality=0.3, speed=0.8, reliability=0.1, breadth=0.9, efficiency=0.4)
    task = TaskRequirementProfile(quality=0.5, speed=0.2, reliability=0.8, breadth=0.6, efficiency=0.7)
    score = fit_score(agent, task)
    assert 0.0 <= score <= 1.0


# ---------------------------------------------------------------------------
# compute_capability_scores
# ---------------------------------------------------------------------------


def test_compute_no_events_returns_defaults(tmp_path):
    db_path = _make_db(tmp_path)
    profile = compute_capability_scores("agent-x", db_path)
    assert profile.quality == _DEFAULT_SCORE
    assert profile.speed == _DEFAULT_SCORE
    assert profile.reliability == _DEFAULT_SCORE
    assert profile.breadth == _DEFAULT_SCORE
    assert profile.efficiency == _DEFAULT_SCORE


def test_compute_all_completed_quality_high(tmp_path):
    db_path = _make_db(tmp_path)
    for i in range(5):
        _insert_event(db_path, "alpha", "task_completed", task_id=i + 1)
    profile = compute_capability_scores("alpha", db_path)
    # 5 completions, 0 failures → quality = 1.0
    assert profile.quality == pytest.approx(1.0)


def test_compute_all_failed_quality_low(tmp_path):
    db_path = _make_db(tmp_path)
    for i in range(5):
        _insert_event(db_path, "beta", "task_failed", task_id=i + 1)
    profile = compute_capability_scores("beta", db_path)
    assert profile.quality == pytest.approx(0.0)


def test_compute_mixed_outcomes_quality(tmp_path):
    db_path = _make_db(tmp_path)
    for i in range(3):
        _insert_event(db_path, "gamma", "task_completed", task_id=i + 1)
    for _i in range(1):
        _insert_event(db_path, "gamma", "task_failed", task_id=4)
    profile = compute_capability_scores("gamma", db_path)
    # 3/4 = 0.75 base quality
    assert 0.7 <= profile.quality <= 0.85


def test_compute_feedback_nudges_quality(tmp_path):
    db_path = _make_db(tmp_path)
    _insert_event(db_path, "delta", "task_completed", task_id=1)
    _insert_event(db_path, "delta", "task_completed", task_id=2)
    _insert_event(db_path, "delta", "feedback_positive")
    _insert_event(db_path, "delta", "feedback_positive")
    _insert_event(db_path, "delta", "feedback_negative")
    profile = compute_capability_scores("delta", db_path)
    assert 0.0 <= profile.quality <= 1.0


def test_compute_speed_no_timing_data(tmp_path):
    db_path = _make_db(tmp_path)
    _insert_event(db_path, "epsilon", "task_completed", task_id=1)
    profile = compute_capability_scores("epsilon", db_path)
    # No started events → no timing data → default
    assert profile.speed == _DEFAULT_SCORE


def test_compute_speed_fast_tasks(tmp_path):
    db_path = _make_db(tmp_path)
    # Start and complete within 60 seconds (very fast)
    _insert_event(db_path, "fast-agent", "task_started", task_id=1, timestamp="2026-01-01T10:00:00.000Z")
    _insert_event(db_path, "fast-agent", "task_completed", task_id=1, timestamp="2026-01-01T10:01:00.000Z")
    profile = compute_capability_scores("fast-agent", db_path)
    # 60s is much faster than 3600s midpoint → speed > 0.5
    assert profile.speed > 0.5


def test_compute_speed_slow_tasks(tmp_path):
    db_path = _make_db(tmp_path)
    # Very slow: 10 hours
    _insert_event(db_path, "slow-agent", "task_started", task_id=1, timestamp="2026-01-01T00:00:00.000Z")
    _insert_event(db_path, "slow-agent", "task_completed", task_id=1, timestamp="2026-01-01T10:00:00.000Z")
    profile = compute_capability_scores("slow-agent", db_path)
    # 36000s >> 3600s midpoint → speed < 0.5
    assert profile.speed < 0.5


def test_compute_reliability_recency_weighted(tmp_path):
    db_path = _make_db(tmp_path)
    # Early success, recent failure — reliability should be reduced
    _insert_event(db_path, "zeta", "task_completed", task_id=1, timestamp="2026-01-01T10:00:00.000Z")
    _insert_event(db_path, "zeta", "task_completed", task_id=2, timestamp="2026-01-02T10:00:00.000Z")
    _insert_event(db_path, "zeta", "task_failed", task_id=3, timestamp="2026-01-03T10:00:00.000Z")
    profile = compute_capability_scores("zeta", db_path)
    assert 0.0 <= profile.reliability <= 1.0
    # Recent failure pulls reliability below pure ratio (2/3 ≈ 0.667)
    assert profile.reliability < 0.8


def test_compute_breadth_with_categories(tmp_path):
    db_path = _make_db(tmp_path)
    for cat in ["python", "docker", "sql", "yaml", "testing"]:
        _insert_event(db_path, "eta", "task_completed", task_id=1, payload={"category": cat})
    profile = compute_capability_scores("eta", db_path)
    expected_min = 5 / _TOTAL_CATEGORIES
    assert profile.breadth >= expected_min


def test_compute_breadth_no_categories(tmp_path):
    db_path = _make_db(tmp_path)
    for i in range(3):
        _insert_event(db_path, "theta", "task_completed", task_id=i + 1)
    profile = compute_capability_scores("theta", db_path)
    # No categories, but some completions → small non-zero breadth
    assert 0.0 <= profile.breadth <= _DEFAULT_SCORE


def test_compute_efficiency_no_cost_data(tmp_path):
    db_path = _make_db(tmp_path)
    _insert_event(db_path, "iota", "task_completed", task_id=1)
    profile = compute_capability_scores("iota", db_path)
    assert profile.efficiency == _DEFAULT_SCORE


def test_compute_efficiency_low_cost(tmp_path):
    db_path = _make_db(tmp_path)
    _insert_event(db_path, "kappa", "task_completed", task_id=1)
    _insert_event(db_path, "kappa", "llm_response", payload={"cost_usd": 0.001})
    profile = compute_capability_scores("kappa", db_path)
    # 0.001 << 0.01 midpoint → efficiency > 0.5
    assert profile.efficiency > 0.5


def test_compute_efficiency_high_cost(tmp_path):
    db_path = _make_db(tmp_path)
    _insert_event(db_path, "lambda", "task_completed", task_id=1)
    _insert_event(db_path, "lambda", "llm_response", payload={"cost_usd": 1.0})
    profile = compute_capability_scores("lambda", db_path)
    # 1.0 >> 0.01 midpoint → efficiency < 0.5
    assert profile.efficiency < 0.5


def test_compute_scores_clamped_to_range(tmp_path):
    db_path = _make_db(tmp_path)
    # Create a scenario with many completions
    for i in range(10):
        _insert_event(db_path, "mu", "task_completed", task_id=i + 1, payload={"category": f"cat{i}"})
    for _ in range(20):
        _insert_event(db_path, "mu", "feedback_positive")
    profile = compute_capability_scores("mu", db_path)
    for val in profile.values():
        assert 0.0 <= val <= 1.0


def test_compute_missing_db_returns_defaults(tmp_path):
    profile = compute_capability_scores("nobody", str(tmp_path / "nonexistent.db"))
    # Should return defaults gracefully (DB created fresh, no events)
    assert profile.quality == _DEFAULT_SCORE


# ---------------------------------------------------------------------------
# suggest_agents
# ---------------------------------------------------------------------------


def test_suggest_agents_empty_roster(tmp_path):
    db_path = _make_db(tmp_path)
    task_req = TaskRequirementProfile(quality=0.8)
    results = suggest_agents(task_req, db_path)
    assert results == []


def test_suggest_agents_ranking(tmp_path):
    db_path = _make_db(tmp_path)
    # Agent A: high quality, low speed
    _insert_agent(
        db_path,
        "agent-a",
        {
            "quality": 0.9,
            "speed": 0.1,
            "reliability": 0.9,
            "breadth": 0.5,
            "efficiency": 0.5,
        },
    )
    # Agent B: lower quality
    _insert_agent(
        db_path,
        "agent-b",
        {
            "quality": 0.4,
            "speed": 0.4,
            "reliability": 0.4,
            "breadth": 0.4,
            "efficiency": 0.4,
        },
    )
    task_req = TaskRequirementProfile(quality=0.8, speed=0.1, reliability=0.8)
    results = suggest_agents(task_req, db_path)
    assert len(results) == 2
    names = [r[0] for r in results]
    assert names[0] == "agent-a"  # better fit


def test_suggest_agents_sorted_descending(tmp_path):
    db_path = _make_db(tmp_path)
    for i, score in enumerate([0.3, 0.7, 0.5]):
        _insert_agent(
            db_path,
            f"agent-{i}",
            {"quality": score, "speed": score, "reliability": score, "breadth": score, "efficiency": score},
        )
    task_req = TaskRequirementProfile(quality=0.5, speed=0.5, reliability=0.5, breadth=0.5, efficiency=0.5)
    results = suggest_agents(task_req, db_path)
    scores = [r[1] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_suggest_agents_returns_all(tmp_path):
    db_path = _make_db(tmp_path)
    for i in range(4):
        _insert_agent(db_path, f"agent-{i}", {})
    task_req = TaskRequirementProfile()
    results = suggest_agents(task_req, db_path)
    assert len(results) == 4


def test_suggest_agents_fit_scores_in_range(tmp_path):
    db_path = _make_db(tmp_path)
    _insert_agent(db_path, "x", {"quality": 0.5, "speed": 0.5, "reliability": 0.5, "breadth": 0.5, "efficiency": 0.5})
    task_req = TaskRequirementProfile(quality=0.8, speed=0.3)
    results = suggest_agents(task_req, db_path)
    for _name, score in results:
        assert 0.0 <= score <= 1.0


def test_suggest_agents_ties_included(tmp_path):
    db_path = _make_db(tmp_path)
    scores = {"quality": 0.5, "speed": 0.5, "reliability": 0.5, "breadth": 0.5, "efficiency": 0.5}
    _insert_agent(db_path, "tie-a", scores)
    _insert_agent(db_path, "tie-b", scores)
    task_req = TaskRequirementProfile(quality=0.5, speed=0.5, reliability=0.5, breadth=0.5, efficiency=0.5)
    results = suggest_agents(task_req, db_path)
    assert len(results) == 2
    assert abs(results[0][1] - results[1][1]) < 1e-9


# ---------------------------------------------------------------------------
# infer_task_requirements
# ---------------------------------------------------------------------------


def _make_task(**kwargs) -> TaskDefinition:
    defaults = {
        "title": "Test task",
        "goal": "Do something",
        "description": "",
        "acceptance_criteria": "",
        "context": "",
        "source": "human",
        "priority": "medium",
        "status": "draft",
    }
    defaults.update(kwargs)
    return TaskDefinition(**defaults)


def test_infer_critical_priority():
    task = _make_task(priority="critical")
    req = infer_task_requirements(task)
    assert req.quality >= 0.8
    assert req.reliability >= 0.8


def test_infer_high_priority():
    task = _make_task(priority="high")
    req = infer_task_requirements(task)
    assert req.quality >= 0.7
    assert req.reliability >= 0.7


def test_infer_medium_priority_baseline():
    task = _make_task(priority="medium")
    req = infer_task_requirements(task)
    assert req.quality == pytest.approx(0.5)
    assert req.reliability == pytest.approx(0.5)


def test_infer_low_priority_reduces_scores():
    task = _make_task(priority="low")
    req = infer_task_requirements(task)
    assert req.quality < 0.5
    assert req.reliability < 0.5


def test_infer_acceptance_criteria_boosts_quality():
    task_with = _make_task(acceptance_criteria="Must pass all tests and meet DoD")
    task_without = _make_task(acceptance_criteria="")
    req_with = infer_task_requirements(task_with)
    req_without = infer_task_requirements(task_without)
    assert req_with.quality > req_without.quality


def test_infer_urgency_keyword_boosts_speed():
    task = _make_task(title="Urgent: fix the production bug ASAP")
    req = infer_task_requirements(task)
    assert req.speed > 0.5


def test_infer_no_urgency_keywords():
    task = _make_task(title="Refactor the data model")
    req = infer_task_requirements(task)
    assert req.speed == pytest.approx(0.5)


def test_infer_many_context_items_boosts_breadth():
    context = "python, docker, sql, yaml, testing, kubernetes, ci-cd"
    task = _make_task(context=context)
    req = infer_task_requirements(task)
    assert req.breadth > 0.5


def test_infer_few_context_items():
    task = _make_task(context="python, docker")
    req = infer_task_requirements(task)
    assert req.breadth == pytest.approx(0.5)


def test_infer_scores_clamped():
    task = _make_task(
        priority="critical",
        acceptance_criteria="Must be perfect",
        title="URGENT ASAP NOW IMMEDIATELY FAST",
        context="a, b, c, d, e, f, g, h",
    )
    req = infer_task_requirements(task)
    for val in req.values():
        assert 0.0 <= val <= 1.0


def test_infer_no_efficiency_heuristic():
    task = _make_task()
    req = infer_task_requirements(task)
    assert req.efficiency == pytest.approx(0.5)


# ---------------------------------------------------------------------------
# DB round-trip — agent capability_scores
# ---------------------------------------------------------------------------


def test_agent_db_roundtrip_capability_scores(tmp_path):
    from kaits.agents import AgentDefinition
    from kaits.db import init_db, load_agent_by_name, save_agent

    db_path = str(tmp_path / "kaits_test.db")
    init_db(db_path)

    scores = {"quality": 0.8, "speed": 0.6, "reliability": 0.9, "breadth": 0.3, "efficiency": 0.7}
    agent = AgentDefinition(
        name="test-agent",
        role="Developer",
        goal="Build things",
        capability_scores=scores,
    )
    save_agent(agent, db_path)

    loaded = load_agent_by_name("test-agent", db_path)
    assert loaded is not None
    assert loaded.capability_scores == scores


def test_agent_db_roundtrip_empty_capability_scores(tmp_path):
    from kaits.agents import AgentDefinition
    from kaits.db import init_db, load_agent_by_name, save_agent

    db_path = str(tmp_path / "kaits_test.db")
    init_db(db_path)

    agent = AgentDefinition(name="plain-agent", role="QA", goal="Test things")
    save_agent(agent, db_path)

    loaded = load_agent_by_name("plain-agent", db_path)
    assert loaded is not None
    assert loaded.capability_scores == {}


# ---------------------------------------------------------------------------
# DB round-trip — task requirement_scores
# ---------------------------------------------------------------------------


def test_task_db_roundtrip_requirement_scores(tmp_path):
    from kaits.db import init_db, load_task, save_task
    from kaits.tasks import TaskDefinition

    db_path = str(tmp_path / "kaits_test.db")
    init_db(db_path)

    scores = {"quality": 0.9, "speed": 0.5, "reliability": 0.8, "breadth": 0.2, "efficiency": 0.6}
    task = TaskDefinition(
        title="Implement feature",
        goal="Add capability X",
        source="human",
        requirement_scores=scores,
    )
    task_id = save_task(task, db_path)

    loaded = load_task(task_id, db_path)
    assert loaded is not None
    assert loaded.requirement_scores == scores


def test_task_db_roundtrip_empty_requirement_scores(tmp_path):
    from kaits.db import init_db, load_task, save_task
    from kaits.tasks import TaskDefinition

    db_path = str(tmp_path / "kaits_test.db")
    init_db(db_path)

    task = TaskDefinition(title="Simple task", goal="Do X", source="human")
    task_id = save_task(task, db_path)

    loaded = load_task(task_id, db_path)
    assert loaded is not None
    assert loaded.requirement_scores == {}

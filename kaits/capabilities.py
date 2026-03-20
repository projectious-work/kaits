"""Agent capability profiles and fit scoring — BACK-075.

Derived from the Dispatch game's pentagon overlay mechanic (see
context/research/dispatch-game-research.md §3): every agent has a
five-dimension capability profile; every task carries a requirement profile;
fit score measures how well the agent covers the requirement.

Scoring is computed from the event log — no manual input required.
"""

from __future__ import annotations

import contextlib
import json
import logging
import math
import sqlite3
from dataclasses import dataclass
from datetime import UTC
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from kaits.tasks import TaskDefinition

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Dimensions
# ---------------------------------------------------------------------------

DIMENSIONS: list[str] = ["quality", "speed", "reliability", "breadth", "efficiency"]

# Default score for agents/tasks with no history (neutral mid-point).
_DEFAULT_SCORE: float = 0.5

# Total count of available task categories recognised in the event log.
# Keep this number conservative — breadth normalises against it.
_TOTAL_CATEGORIES: int = 20


# ---------------------------------------------------------------------------
# CapabilityProfile
# ---------------------------------------------------------------------------


@dataclass
class CapabilityProfile:
    """Five-dimension capability profile for an agent.

    All scores are in [0.0, 1.0]:
        quality     — output correctness / review ratings
        speed       — completion time efficiency
        reliability — consistency / low error rate
        breadth     — range of task types handled
        efficiency  — token economy / cost per outcome
    """

    quality: float = _DEFAULT_SCORE
    speed: float = _DEFAULT_SCORE
    reliability: float = _DEFAULT_SCORE
    breadth: float = _DEFAULT_SCORE
    efficiency: float = _DEFAULT_SCORE

    @classmethod
    def dimensions(cls) -> list[str]:
        """Return the ordered list of dimension names."""
        return list(DIMENSIONS)

    def values(self) -> list[float]:
        """Return scores in dimension order."""
        return [self.quality, self.speed, self.reliability, self.breadth, self.efficiency]

    def to_dict(self) -> dict[str, float]:
        """Serialise to a plain dict."""
        return {dim: getattr(self, dim) for dim in DIMENSIONS}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CapabilityProfile:
        """Deserialise from a plain dict. Missing keys default to 0.5."""
        return cls(
            quality=float(data.get("quality", _DEFAULT_SCORE)),
            speed=float(data.get("speed", _DEFAULT_SCORE)),
            reliability=float(data.get("reliability", _DEFAULT_SCORE)),
            breadth=float(data.get("breadth", _DEFAULT_SCORE)),
            efficiency=float(data.get("efficiency", _DEFAULT_SCORE)),
        )

    def area(self) -> float:
        """Polygon area of the radar chart (regular pentagon formula).

        For a regular pentagon with vertices at distance r_i from the centre
        the shoelace area is (1/2) * sum_i(r_i * r_{i+1} * sin(2π/n)).
        """
        n = len(DIMENSIONS)
        angle = 2 * math.pi / n
        s = self.values()
        total = 0.0
        for i in range(n):
            total += s[i] * s[(i + 1) % n] * math.sin(angle)
        return 0.5 * total


# ---------------------------------------------------------------------------
# TaskRequirementProfile
# ---------------------------------------------------------------------------


@dataclass
class TaskRequirementProfile:
    """Five-dimension requirement profile for a task.

    Same shape as CapabilityProfile — describes what the task demands from
    the agent that handles it.  Scores of 0.0 mean "no requirement" on that
    dimension (automatic pass).
    """

    quality: float = 0.0
    speed: float = 0.0
    reliability: float = 0.0
    breadth: float = 0.0
    efficiency: float = 0.0

    @classmethod
    def dimensions(cls) -> list[str]:
        """Return the ordered list of dimension names."""
        return list(DIMENSIONS)

    def values(self) -> list[float]:
        """Return scores in dimension order."""
        return [self.quality, self.speed, self.reliability, self.breadth, self.efficiency]

    def to_dict(self) -> dict[str, float]:
        """Serialise to a plain dict."""
        return {dim: getattr(self, dim) for dim in DIMENSIONS}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskRequirementProfile:
        """Deserialise from a plain dict. Missing keys default to 0.0."""
        return cls(
            quality=float(data.get("quality", 0.0)),
            speed=float(data.get("speed", 0.0)),
            reliability=float(data.get("reliability", 0.0)),
            breadth=float(data.get("breadth", 0.0)),
            efficiency=float(data.get("efficiency", 0.0)),
        )

    def area(self) -> float:
        """Polygon area of the radar chart (regular pentagon formula)."""
        n = len(DIMENSIONS)
        angle = 2 * math.pi / n
        s = self.values()
        total = 0.0
        for i in range(n):
            total += s[i] * s[(i + 1) % n] * math.sin(angle)
        return 0.5 * total


# ---------------------------------------------------------------------------
# Fit scoring
# ---------------------------------------------------------------------------


def fit_score(agent: CapabilityProfile, task: TaskRequirementProfile) -> float:
    """Calculate how well an agent's capabilities match task requirements.

    Returns 0.0-1.0 where 1.0 means the agent fully covers all requirements.

    Per-dimension: min(agent_score, task_score) / task_score if task_score > 0,
    else 1.0 (no requirement = automatic pass).  Final score is the average
    across all five dimensions.
    """
    agent_vals = agent.values()
    task_vals = task.values()
    per_dim: list[float] = []
    for a, t in zip(agent_vals, task_vals, strict=False):
        if t <= 0.0:
            per_dim.append(1.0)
        else:
            per_dim.append(min(a, t) / t)
    return sum(per_dim) / len(per_dim)


# ---------------------------------------------------------------------------
# Scoring engine
# ---------------------------------------------------------------------------


def _sigmoid_normalize(value: float, midpoint: float = 1.0, steepness: float = 2.0) -> float:
    """Map a positive value to [0, 1] via a sigmoid centred at midpoint.

    Values at the midpoint score ~0.5.  Very small values score near 0;
    very large values score near 1.  We invert so that *smaller* times score
    higher (faster = better).
    """
    # Logistic: 1 / (1 + exp(-steepness * (midpoint - value) / midpoint))
    try:
        return 1.0 / (1.0 + math.exp(steepness * (value - midpoint) / max(midpoint, 1e-9)))
    except OverflowError:
        return 0.0


def compute_capability_scores(agent_name: str, db_path: str = "") -> CapabilityProfile:
    """Derive capability scores from the event log for a given agent.

    Queries the event_log table directly via sqlite3.  Returns a neutral
    CapabilityProfile (all 0.5) for agents with no history.

    Args:
        agent_name: The agent name to compute scores for.
        db_path: Path to the SQLite database.  Uses "kaits.db" if empty.

    Returns:
        CapabilityProfile with scores derived from event history.
    """
    if not db_path:
        db_path = "kaits.db"

    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        try:
            return _compute_scores_conn(agent_name, conn)
        finally:
            conn.close()
    except sqlite3.OperationalError as exc:
        logger.warning("compute_capability_scores: DB error for agent %r: %s", agent_name, exc)
        return CapabilityProfile()


def _compute_scores_conn(agent_name: str, conn: sqlite3.Connection) -> CapabilityProfile:
    """Internal: compute scores using an open connection."""
    # ------------------------------------------------------------------
    # Fetch all relevant events for this agent
    # ------------------------------------------------------------------
    cursor = conn.execute(
        """SELECT event_type, timestamp, payload
             FROM event_log
            WHERE agent_id = ?
            ORDER BY id ASC""",
        (agent_name,),
    )
    rows = cursor.fetchall()

    if not rows:
        logger.debug("compute_capability_scores: no events for agent %r — returning defaults", agent_name)
        return CapabilityProfile()

    # ------------------------------------------------------------------
    # Parse events into categorised lists
    # ------------------------------------------------------------------
    completed: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    started_ts: dict[int, str] = {}  # task_id → timestamp
    feedback_pos: int = 0
    feedback_neg: int = 0
    task_categories: set[str] = set()
    cost_entries: list[float] = []  # cost_usd per completed task

    for row in rows:
        event_type: str = row["event_type"]
        ts: str = row["timestamp"]
        payload: dict[str, Any] = {}
        with contextlib.suppress(json.JSONDecodeError, TypeError):
            payload = json.loads(row["payload"]) if row["payload"] else {}

        # Re-read task_id from the event row if available (not in payload)
        task_id: int | None = None
        try:
            trow = dict(row)
            task_id = trow.get("task_id")
        except Exception:
            pass

        if event_type == "task_started" and task_id is not None:
            started_ts[task_id] = ts

        elif event_type == "task_completed":
            completed.append({"task_id": task_id, "ts": ts, "payload": payload})
            cat = payload.get("category", payload.get("task_type", ""))
            if cat:
                task_categories.add(str(cat))

        elif event_type == "task_failed":
            failed.append({"task_id": task_id, "ts": ts, "payload": payload})

        elif event_type == "feedback_positive":
            feedback_pos += 1

        elif event_type == "feedback_negative":
            feedback_neg += 1

        elif event_type == "llm_response":
            cost = payload.get("cost_usd")
            if cost is not None:
                with contextlib.suppress(TypeError, ValueError):
                    cost_entries.append(float(cost))

    # ------------------------------------------------------------------
    # Re-fetch with task_id column explicitly
    # ------------------------------------------------------------------
    cursor2 = conn.execute(
        """SELECT event_type, timestamp, task_id, payload
             FROM event_log
            WHERE agent_id = ?
            ORDER BY id ASC""",
        (agent_name,),
    )
    rows2 = cursor2.fetchall()

    # Re-parse with task_id column properly available
    completed = []
    failed = []
    started_ts = {}
    feedback_pos = 0
    feedback_neg = 0
    task_categories = set()
    cost_entries = []

    for row in rows2:
        event_type = row["event_type"]
        ts = row["timestamp"]
        task_id = row["task_id"]
        payload = {}
        with contextlib.suppress(json.JSONDecodeError, TypeError):
            payload = json.loads(row["payload"]) if row["payload"] else {}

        if event_type == "task_started" and task_id is not None:
            started_ts[task_id] = ts

        elif event_type == "task_completed":
            completed.append({"task_id": task_id, "ts": ts, "payload": payload})
            cat = payload.get("category", payload.get("task_type", ""))
            if cat:
                task_categories.add(str(cat))

        elif event_type == "task_failed":
            failed.append({"task_id": task_id, "ts": ts, "payload": payload})

        elif event_type == "feedback_positive":
            feedback_pos += 1

        elif event_type == "feedback_negative":
            feedback_neg += 1

        elif event_type == "llm_response":
            cost = payload.get("cost_usd")
            if cost is not None:
                with contextlib.suppress(TypeError, ValueError):
                    cost_entries.append(float(cost))

    total_outcomes = len(completed) + len(failed)

    # ------------------------------------------------------------------
    # Quality: completion ratio, weighted by feedback
    # ------------------------------------------------------------------
    if total_outcomes == 0:
        quality = _DEFAULT_SCORE
    else:
        base_quality = len(completed) / total_outcomes
        # Nudge by feedback: each positive/negative shifts by a small delta
        feedback_total = feedback_pos + feedback_neg
        if feedback_total > 0:
            feedback_signal = feedback_pos / feedback_total  # 0..1
            # Weighted blend: 80% completion ratio, 20% feedback signal
            quality = 0.8 * base_quality + 0.2 * feedback_signal
        else:
            quality = base_quality
    quality = max(0.0, min(1.0, quality))

    # ------------------------------------------------------------------
    # Speed: inverse normalised average completion time (seconds)
    # ------------------------------------------------------------------
    durations_sec: list[float] = []
    for ev in completed:
        tid = ev.get("task_id")
        if tid is not None and tid in started_ts:
            try:
                start = _parse_iso(started_ts[tid])
                end = _parse_iso(ev["ts"])
                delta = (end - start).total_seconds()
                if delta > 0:
                    durations_sec.append(delta)
            except Exception:
                pass

    if durations_sec:
        avg_sec = sum(durations_sec) / len(durations_sec)
        # Midpoint: 3600 seconds (1 hour). Faster = higher score.
        speed = _sigmoid_normalize(avg_sec, midpoint=3600.0, steepness=1.5)
    else:
        speed = _DEFAULT_SCORE
    speed = max(0.0, min(1.0, speed))

    # ------------------------------------------------------------------
    # Reliability: 1 - failure_rate, recency-weighted
    # ------------------------------------------------------------------
    if total_outcomes == 0:
        reliability = _DEFAULT_SCORE
    else:
        # Assign recency weights: more recent events get higher weight
        all_outcomes = [(ev, "ok") for ev in completed] + [(ev, "fail") for ev in failed]
        # Sort by timestamp
        with contextlib.suppress(Exception):
            all_outcomes.sort(key=lambda x: x[0]["ts"])
        n = len(all_outcomes)
        weights = [1.0 + (i / max(n - 1, 1)) for i in range(n)]  # 1.0 .. 2.0
        weighted_success = sum(w for (ev, outcome), w in zip(all_outcomes, weights, strict=False) if outcome == "ok")
        weighted_total = sum(weights)
        reliability = weighted_success / weighted_total if weighted_total > 0 else _DEFAULT_SCORE
    reliability = max(0.0, min(1.0, reliability))

    # ------------------------------------------------------------------
    # Breadth: distinct categories / _TOTAL_CATEGORIES
    # ------------------------------------------------------------------
    # Also count distinct skills referenced in completed task payloads
    skills_used: set[str] = set()
    for ev in completed:
        skills = ev["payload"].get("skills", [])
        if isinstance(skills, list):
            skills_used.update(str(s) for s in skills)
    all_categories = task_categories | skills_used
    breadth = min(len(all_categories) / _TOTAL_CATEGORIES, 1.0)
    # If no category data, default to a small non-zero value per completed task
    if not all_categories and len(completed) > 0:
        breadth = min(len(completed) / (_TOTAL_CATEGORIES * 2), _DEFAULT_SCORE)
    if total_outcomes == 0:
        breadth = _DEFAULT_SCORE
    breadth = max(0.0, min(1.0, breadth))

    # ------------------------------------------------------------------
    # Efficiency: lower cost per completed task = higher score
    # ------------------------------------------------------------------
    if not cost_entries or len(completed) == 0:
        efficiency = _DEFAULT_SCORE
    else:
        avg_cost = sum(cost_entries) / len(completed)
        # Midpoint: $0.01 per task. Cheaper = higher score.
        efficiency = _sigmoid_normalize(avg_cost, midpoint=0.01, steepness=3.0)
    efficiency = max(0.0, min(1.0, efficiency))

    logger.debug(
        "compute_capability_scores: agent=%r q=%.2f s=%.2f r=%.2f b=%.2f e=%.2f",
        agent_name,
        quality,
        speed,
        reliability,
        breadth,
        efficiency,
    )
    return CapabilityProfile(
        quality=quality,
        speed=speed,
        reliability=reliability,
        breadth=breadth,
        efficiency=efficiency,
    )


def _parse_iso(ts: str):  # type: ignore[return]
    """Parse an ISO-8601 UTC timestamp string into a datetime."""
    from datetime import datetime

    ts = ts.rstrip("Z")
    try:
        return datetime.fromisoformat(ts).replace(tzinfo=UTC)
    except ValueError:
        # Fallback: strip fractional seconds
        return datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC)


# ---------------------------------------------------------------------------
# Agent suggestion
# ---------------------------------------------------------------------------


def suggest_agents(
    task_req: TaskRequirementProfile,
    db_path: str = "",
    apply_degradation_effects: bool = True,
) -> list[tuple[str, float]]:
    """Return agents sorted by fit score descending for the given task requirements.

    Reads the agents table to get the roster, then scores each agent using their
    stored capability_scores.  Falls back to computing live scores from the event
    log for agents with empty stored profiles.

    When ``apply_degradation_effects`` is True (the default), each agent's base
    profile is multiplied by their degradation factor before scoring — degraded
    agents therefore rank lower automatically.

    Args:
        task_req: The task's requirement profile.
        db_path: Path to the SQLite database.  Uses "kaits.db" if empty.
        apply_degradation_effects: Whether to apply degradation multipliers.

    Returns:
        List of (agent_name, fit_score) tuples, sorted descending by fit score.
    """
    if not db_path:
        db_path = "kaits.db"

    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        try:
            return _suggest_agents_conn(task_req, conn, db_path, apply_degradation_effects)
        finally:
            conn.close()
    except sqlite3.OperationalError as exc:
        logger.warning("suggest_agents: DB error: %s", exc)
        return []


def _suggest_agents_conn(
    task_req: TaskRequirementProfile,
    conn: sqlite3.Connection,
    db_path: str,
    apply_degradation_effects: bool = True,
) -> list[tuple[str, float]]:
    """Internal: suggest agents using an open connection."""
    try:
        cursor = conn.execute("SELECT name, capability_scores, degradation_level FROM agents ORDER BY name ASC")
        rows = cursor.fetchall()
    except sqlite3.OperationalError:
        try:
            cursor = conn.execute("SELECT name, capability_scores FROM agents ORDER BY name ASC")
            rows = cursor.fetchall()
        except sqlite3.OperationalError:
            # capability_scores column not yet migrated
            cursor = conn.execute("SELECT name FROM agents ORDER BY name ASC")
            rows = [(row["name"], "{}", 0) for row in cursor.fetchall()]

    results: list[tuple[str, float]] = []
    for row in rows:
        row_dict = dict(row)
        name: str = row_dict["name"]
        scores_json: str = row_dict.get("capability_scores") or "{}"
        try:
            scores_dict: dict[str, float] = json.loads(scores_json) if scores_json else {}
        except (json.JSONDecodeError, TypeError):
            scores_dict = {}

        base_profile = (
            CapabilityProfile.from_dict(scores_dict) if scores_dict else compute_capability_scores(name, db_path)
        )

        if apply_degradation_effects:
            from kaits.degradation import DEGRADATION_MULTIPLIERS

            deg_level = int(row_dict.get("degradation_level") or 0)
            multiplier = DEGRADATION_MULTIPLIERS.get(deg_level, 1.0)
            if multiplier < 1.0:
                profile = CapabilityProfile(
                    quality=base_profile.quality * multiplier,
                    speed=base_profile.speed * multiplier,
                    reliability=base_profile.reliability * multiplier,
                    breadth=base_profile.breadth * multiplier,
                    efficiency=base_profile.efficiency * multiplier,
                )
            else:
                profile = base_profile
        else:
            profile = base_profile

        score = fit_score(profile, task_req)
        results.append((name, score))

    results.sort(key=lambda x: x[1], reverse=True)
    return results


# ---------------------------------------------------------------------------
# Infer task requirements
# ---------------------------------------------------------------------------


def infer_task_requirements(task: TaskDefinition) -> TaskRequirementProfile:
    """Heuristically infer requirement scores from task metadata.

    Mapping rules:
    - priority critical/high → higher quality + reliability
    - acceptance_criteria set → higher quality
    - Short expected duration (detected via keywords) → higher speed
    - Multiple skills referenced → higher breadth
    - No cost pressure heuristic (defaults to moderate efficiency)

    Args:
        task: A TaskDefinition instance.

    Returns:
        TaskRequirementProfile with inferred scores.
    """
    quality = 0.5
    speed = 0.5
    reliability = 0.5
    breadth = 0.5
    efficiency = 0.5

    # Priority → quality + reliability
    priority_boost: dict[str, float] = {
        "critical": 0.4,
        "high": 0.25,
        "medium": 0.0,
        "low": -0.1,
    }
    boost = priority_boost.get(task.priority, 0.0)
    quality += boost
    reliability += boost

    # Acceptance criteria → quality
    if task.acceptance_criteria and task.acceptance_criteria.strip():
        quality += 0.2

    # Urgency keywords in title/description → speed
    urgency_keywords = {"urgent", "asap", "immediately", "fast", "quick", "today", "now", "rush"}
    combined_text = (task.title + " " + task.description + " " + task.goal).lower()
    if any(kw in combined_text for kw in urgency_keywords):
        speed += 0.3

    # Skill count in context or description → breadth
    # Count comma-separated items in context as a proxy for skill references
    context_items = [s.strip() for s in task.context.split(",") if s.strip()]
    if len(context_items) >= 5:
        breadth += 0.3
    elif len(context_items) >= 3:
        breadth += 0.15

    # Clamp all to [0.0, 1.0]
    return TaskRequirementProfile(
        quality=max(0.0, min(1.0, quality)),
        speed=max(0.0, min(1.0, speed)),
        reliability=max(0.0, min(1.0, reliability)),
        breadth=max(0.0, min(1.0, breadth)),
        efficiency=max(0.0, min(1.0, efficiency)),
    )

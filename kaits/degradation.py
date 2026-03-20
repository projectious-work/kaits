"""Cascading degradation — performance decline from repeated failures (BACK-079).

Inspired by the Dispatch game's injury system (§2.3): repeated failures degrade an
agent's effective capability profile, with the most severe state forcing resting.

Degradation levels
------------------
HEALTHY  (0) — normal operation, full capabilities
DEGRADED (1) — 25 % reduction, warning state
CRITICAL (2) — 50 % reduction, forced resting (cannot accept tasks)

The system uses a check-on-access pattern — no background timers.  Call
``update_degradation()`` after a task failure to refresh the persisted level,
and ``check_auto_recovery()`` periodically (e.g. on heartbeat) to clear
stale degradation.
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import UTC, datetime, timedelta

from kaits.availability import RESTING, _connect
from kaits.capabilities import CapabilityProfile
from kaits.config import settings
from kaits.event_log import append_event

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Degradation level constants
# ---------------------------------------------------------------------------

HEALTHY = 0
DEGRADED = 1
CRITICAL = 2

DEGRADATION_LABELS: dict[int, str] = {
    HEALTHY: "healthy",
    DEGRADED: "degraded",
    CRITICAL: "critical",
}

# Multipliers applied to all capability dimension scores.
DEGRADATION_MULTIPLIERS: dict[int, float] = {
    HEALTHY: 1.0,
    DEGRADED: 0.75,
    CRITICAL: 0.5,
}


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------


def check_degradation(agent_name: str, db_path: str = "") -> int:
    """Check what degradation level an agent should have based on recent failures.

    Counts ``task_failed`` events for this agent in the last 24 hours and maps
    the count to a level using the configurable threshold:
    - count >= threshold * 2 → CRITICAL
    - count >= threshold     → DEGRADED
    - otherwise              → HEALTHY

    Args:
        agent_name: The agent's name key (matches event_log.agent_id).
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        Degradation level integer (HEALTHY=0, DEGRADED=1, CRITICAL=2).
    """
    resolved_db = db_path or settings.db_path
    threshold = settings.degradation_failure_threshold
    since = (datetime.now(UTC) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S")

    try:
        conn = _connect(resolved_db)
        try:
            row = conn.execute(
                """SELECT COUNT(*) AS cnt
                     FROM event_log
                    WHERE agent_id = ?
                      AND event_type = 'task_failed'
                      AND timestamp >= ?""",
                (agent_name, since),
            ).fetchone()
            count: int = row["cnt"] if row else 0
        finally:
            conn.close()
    except sqlite3.OperationalError:
        logger.warning("check_degradation: DB error for agent %s; defaulting to HEALTHY", agent_name)
        return HEALTHY

    if count >= threshold * 2:
        level = CRITICAL
    elif count >= threshold:
        level = DEGRADED
    else:
        level = HEALTHY

    logger.debug(
        "check_degradation: agent=%s failures_24h=%d threshold=%d → %s",
        agent_name,
        count,
        threshold,
        DEGRADATION_LABELS[level],
    )
    return level


def apply_degradation(profile: CapabilityProfile, level: int) -> CapabilityProfile:
    """Return a new CapabilityProfile with all scores multiplied by the degradation factor.

    Args:
        profile: The base capability profile.
        level: Degradation level (HEALTHY, DEGRADED, or CRITICAL).

    Returns:
        A new CapabilityProfile with scores scaled by the multiplier for the level.
        The original profile is not modified.
    """
    multiplier = DEGRADATION_MULTIPLIERS.get(level, 1.0)
    if multiplier == 1.0:
        return profile  # no-op for HEALTHY — avoid allocation
    return CapabilityProfile(
        quality=profile.quality * multiplier,
        speed=profile.speed * multiplier,
        reliability=profile.reliability * multiplier,
        breadth=profile.breadth * multiplier,
        efficiency=profile.efficiency * multiplier,
    )


def effective_capability(agent_name: str, db_path: str = "") -> CapabilityProfile:
    """Get the agent's effective capability profile (base scores x degradation multiplier).

    Reads both the stored ``capability_scores`` JSON from the agents table and
    the current ``degradation_level`` column, then applies the multiplier.

    Falls back to a neutral CapabilityProfile (all 0.5) if the agent is not
    found or the DB column is absent.

    Args:
        agent_name: The agent's name key.
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        CapabilityProfile with degradation applied.
    """
    import contextlib
    import json

    resolved_db = db_path or settings.db_path

    try:
        conn = _connect(resolved_db)
        try:
            row = conn.execute(
                "SELECT capability_scores, degradation_level FROM agents WHERE name = ?",
                (agent_name,),
            ).fetchone()
        finally:
            conn.close()
    except sqlite3.OperationalError:
        logger.warning("effective_capability: DB error for agent %s", agent_name)
        return CapabilityProfile()

    if row is None:
        logger.debug("effective_capability: agent %r not found — returning defaults", agent_name)
        return CapabilityProfile()

    # Parse stored capability scores
    row_dict = dict(row)
    scores_raw = row_dict.get("capability_scores", "{}")
    scores_dict: dict[str, float] = {}
    with contextlib.suppress(Exception):
        scores_dict = json.loads(scores_raw) if scores_raw else {}
    base = CapabilityProfile.from_dict(scores_dict) if scores_dict else CapabilityProfile()

    # Read degradation level — gracefully handle missing column
    try:
        raw_level = row_dict.get("degradation_level")
        level: int = int(raw_level) if raw_level is not None else HEALTHY
    except (KeyError, TypeError, ValueError):
        level = HEALTHY

    return apply_degradation(base, level)


def _get_current_degradation(conn: sqlite3.Connection, agent_name: str) -> int:
    """Read the current degradation_level from an open connection. Returns HEALTHY on error."""
    try:
        row = conn.execute(
            "SELECT degradation_level FROM agents WHERE name = ?",
            (agent_name,),
        ).fetchone()
        if row is None:
            return HEALTHY
        val = row["degradation_level"]
        return int(val) if val is not None else HEALTHY
    except (sqlite3.OperationalError, TypeError, ValueError):
        return HEALTHY


def _set_degradation(conn: sqlite3.Connection, agent_name: str, level: int) -> None:
    """Persist degradation_level to the agents table (open connection)."""
    conn.execute(
        "UPDATE agents SET degradation_level = ? WHERE name = ?",
        (level, agent_name),
    )
    conn.commit()


def update_degradation(agent_name: str, db_path: str = "") -> int:
    """Check and persist the agent's degradation level.  Returns the new level.

    Steps:
    1. Compute the appropriate level from recent failure count.
    2. Persist it to the DB.
    3. If the level increased, emit an ``agent_degraded`` event.
    4. If the level reaches CRITICAL, also force availability to ``resting``.

    Args:
        agent_name: The agent's name key.
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        New degradation level integer.
    """
    resolved_db = db_path or settings.db_path
    new_level = check_degradation(agent_name, resolved_db)

    try:
        conn = _connect(resolved_db)
        try:
            current_level = _get_current_degradation(conn, agent_name)
            _set_degradation(conn, agent_name, new_level)
        finally:
            conn.close()
    except sqlite3.OperationalError:
        logger.warning("update_degradation: DB error for agent %s; returning computed level", agent_name)
        return new_level

    if new_level > current_level:
        logger.warning(
            "degradation: agent=%s level %s→%s",
            agent_name,
            DEGRADATION_LABELS.get(current_level, str(current_level)),
            DEGRADATION_LABELS[new_level],
        )
        append_event(
            event_type="agent_degraded",
            source="system",
            agent_id=agent_name,
            payload={
                "previous_level": current_level,
                "new_level": new_level,
                "label": DEGRADATION_LABELS[new_level],
            },
            db_path=resolved_db,
        )

    # Force resting when critical
    if new_level == CRITICAL:
        try:
            conn2 = _connect(resolved_db)
            try:
                row = conn2.execute("SELECT availability FROM agents WHERE name = ?", (agent_name,)).fetchone()
                if row and row["availability"] != RESTING:
                    conn2.execute(
                        "UPDATE agents SET availability = ? WHERE name = ?",
                        (RESTING, agent_name),
                    )
                    conn2.commit()
                    logger.info("degradation: agent=%s forced to resting (CRITICAL)", agent_name)
            finally:
                conn2.close()
        except sqlite3.OperationalError:
            logger.warning("update_degradation: could not force resting for agent %s", agent_name)

    return new_level


def recover_agent(agent_name: str, db_path: str = "") -> int:
    """Reset the agent's degradation level to HEALTHY.  Emits ``agent_recovered`` event.

    Args:
        agent_name: The agent's name key.
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        New degradation level (always HEALTHY = 0).
    """
    resolved_db = db_path or settings.db_path

    try:
        conn = _connect(resolved_db)
        try:
            current_level = _get_current_degradation(conn, agent_name)
            _set_degradation(conn, agent_name, HEALTHY)
        finally:
            conn.close()
    except sqlite3.OperationalError:
        logger.warning("recover_agent: DB error for agent %s", agent_name)
        return HEALTHY

    if current_level != HEALTHY:
        logger.info("degradation: agent=%s recovered (%s→healthy)", agent_name, DEGRADATION_LABELS.get(current_level))
        append_event(
            event_type="agent_recovered",
            source="system",
            agent_id=agent_name,
            payload={"previous_level": current_level},
            db_path=resolved_db,
        )

    return HEALTHY


def check_auto_recovery(agent_name: str, db_path: str = "") -> bool:
    """Check if the agent qualifies for automatic recovery and apply it if so.

    Auto-recovery conditions:
    - Current degradation_level > HEALTHY
    - No ``task_failed`` events in the last ``degradation_recovery_hours`` hours

    Args:
        agent_name: The agent's name key.
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        True if the agent was auto-recovered; False otherwise.
    """
    resolved_db = db_path or settings.db_path

    # Quick exit: check current level
    try:
        conn = _connect(resolved_db)
        try:
            current_level = _get_current_degradation(conn, agent_name)
        finally:
            conn.close()
    except sqlite3.OperationalError:
        return False

    if current_level == HEALTHY:
        return False

    # Check recent failures
    recovery_hours = settings.degradation_recovery_hours
    since = (datetime.now(UTC) - timedelta(hours=recovery_hours)).strftime("%Y-%m-%dT%H:%M:%S")

    try:
        conn2 = _connect(resolved_db)
        try:
            row = conn2.execute(
                """SELECT COUNT(*) AS cnt
                     FROM event_log
                    WHERE agent_id = ?
                      AND event_type = 'task_failed'
                      AND timestamp >= ?""",
                (agent_name, since),
            ).fetchone()
            recent_failures = row["cnt"] if row else 0
        finally:
            conn2.close()
    except sqlite3.OperationalError:
        return False

    if recent_failures == 0:
        logger.info(
            "degradation: auto-recovery triggered for agent=%s (no failures in last %dh)",
            agent_name,
            recovery_hours,
        )
        recover_agent(agent_name, resolved_db)
        return True

    return False

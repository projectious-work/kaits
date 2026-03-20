"""Agent availability state machine — Dispatch-inspired hero states (BACK-078).

Implements a four-state lifecycle for agents, mirroring the Busy→Returning→Resting
cooldown model from the Dispatch game (see context/research/dispatch-game-research.md §7.1).

States
------
available   — idle, ready to accept a new task
busy        — actively working on a task
returning   — task done, brief transition window before next assignment
resting     — cooling off after heavy workload; cannot be assigned

Transitions
-----------
available  + task_assigned     → busy
busy       + task_completed    → returning
busy       + task_failed       → returning
returning  + cooldown_expired  → available   (workload below threshold)
returning  + cooldown_expired  → resting     (workload above threshold)
resting    + rest_expired      → available
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import UTC, datetime, timedelta
from typing import Any

from kaits.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# State constants
# ---------------------------------------------------------------------------

AVAILABLE = "available"
BUSY = "busy"
RETURNING = "returning"
RESTING = "resting"

VALID_STATES: set[str] = {AVAILABLE, BUSY, RETURNING, RESTING}

# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

EVENT_TASK_ASSIGNED = "task_assigned"
EVENT_TASK_COMPLETED = "task_completed"
EVENT_TASK_FAILED = "task_failed"
EVENT_COOLDOWN_EXPIRED = "cooldown_expired"
EVENT_REST_EXPIRED = "rest_expired"

VALID_EVENTS: set[str] = {
    EVENT_TASK_ASSIGNED,
    EVENT_TASK_COMPLETED,
    EVENT_TASK_FAILED,
    EVENT_COOLDOWN_EXPIRED,
    EVENT_REST_EXPIRED,
}

# ---------------------------------------------------------------------------
# Transition table
# ---------------------------------------------------------------------------

# (current_state, event) → next_state
# The "returning + cooldown_expired" case is context-dependent — handled separately.
_TRANSITIONS: dict[tuple[str, str], str] = {
    (AVAILABLE, EVENT_TASK_ASSIGNED): BUSY,
    (BUSY, EVENT_TASK_COMPLETED): RETURNING,
    (BUSY, EVENT_TASK_FAILED): RETURNING,
    (RESTING, EVENT_REST_EXPIRED): AVAILABLE,
}


# ---------------------------------------------------------------------------
# Core state machine
# ---------------------------------------------------------------------------


def transition(current: str, event: str, context: dict[str, Any] | None = None) -> str:
    """Compute the next availability state given current state and event.

    Args:
        current: Current state string (one of VALID_STATES).
        event: Trigger event string (one of VALID_EVENTS).
        context: Optional dict with workload info.  Keys used:
            - ``tasks_completed_last_hour`` (int): tasks finished in the last hour.
            - ``threshold`` (int): override for rest threshold (default: settings value).

    Returns:
        New state string.

    Raises:
        ValueError: If the transition is not valid for the current state/event.
    """
    if current not in VALID_STATES:
        raise ValueError(f"Invalid current state: {current!r}.  Must be one of {sorted(VALID_STATES)}")
    if event not in VALID_EVENTS:
        raise ValueError(f"Invalid event: {event!r}.  Must be one of {sorted(VALID_EVENTS)}")

    # Special case: returning + cooldown_expired → depends on workload
    if current == RETURNING and event == EVENT_COOLDOWN_EXPIRED:
        ctx = context or {}
        threshold = int(ctx.get("threshold", settings.agent_rest_threshold))
        tasks_done = int(ctx.get("tasks_completed_last_hour", 0))
        if tasks_done >= threshold:
            logger.debug("returning → resting (tasks_done=%d >= threshold=%d)", tasks_done, threshold)
            return RESTING
        logger.debug("returning → available (tasks_done=%d < threshold=%d)", tasks_done, threshold)
        return AVAILABLE

    key = (current, event)
    if key not in _TRANSITIONS:
        raise ValueError(
            f"No valid transition from {current!r} on event {event!r}. "
            f"Valid transitions from {current!r}: "
            + ", ".join(e for (s, e) in _TRANSITIONS if s == current)
        )
    return _TRANSITIONS[key]


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------


def _connect(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with WAL mode and row factory."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


# ---------------------------------------------------------------------------
# High-level helpers
# ---------------------------------------------------------------------------


def should_rest(agent_name: str, db_path: str = "", threshold: int = -1) -> bool:
    """Check if agent has completed >= threshold tasks in the last hour.

    Args:
        agent_name: Agent's name key (matches event_log.agent_id).
        db_path: Path to the SQLite database.  Defaults to settings.db_path.
        threshold: Override for the rest threshold.  -1 means use settings value.

    Returns:
        True if the agent should enter resting state.
    """
    resolved_db = db_path or settings.db_path
    if threshold < 0:
        threshold = settings.agent_rest_threshold

    one_hour_ago = (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")

    try:
        conn = _connect(resolved_db)
        try:
            row = conn.execute(
                """SELECT COUNT(*) AS cnt
                     FROM event_log
                    WHERE agent_id = ?
                      AND event_type IN ('task_completed', 'task_failed')
                      AND timestamp >= ?""",
                (agent_name, one_hour_ago),
            ).fetchone()
            count = row["cnt"] if row else 0
        finally:
            conn.close()
    except Exception:
        logger.warning("should_rest: DB error for agent %s; defaulting to False", agent_name, exc_info=True)
        return False

    logger.debug("should_rest: agent=%s count=%d threshold=%d", agent_name, count, threshold)
    return count >= threshold


def get_cooldown_remaining(agent_name: str, db_path: str = "") -> float:
    """Return seconds remaining in current cooldown/rest period.

    Uses ``last_task_completed_at`` to calculate elapsed time.  The duration
    used depends on the agent's current availability state:
    - ``returning`` → ``agent_returning_duration_seconds``
    - ``resting``   → ``agent_rest_duration_seconds``
    - other states  → 0.0

    Args:
        agent_name: Agent's name key.
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        Seconds remaining (float).  0.0 if not in a cooldown state or expired.
    """
    resolved_db = db_path or settings.db_path

    try:
        conn = _connect(resolved_db)
        try:
            row = conn.execute(
                "SELECT availability, last_task_completed_at FROM agents WHERE name = ?",
                (agent_name,),
            ).fetchone()
        finally:
            conn.close()
    except Exception:
        logger.warning("get_cooldown_remaining: DB error for agent %s", agent_name, exc_info=True)
        return 0.0

    if row is None:
        return 0.0

    state: str = row["availability"] or AVAILABLE
    completed_at: str | None = row["last_task_completed_at"]

    if state not in (RETURNING, RESTING) or not completed_at:
        return 0.0

    duration = (
        settings.agent_returning_duration_seconds if state == RETURNING else settings.agent_rest_duration_seconds
    )

    try:
        started = datetime.fromisoformat(completed_at.replace("Z", "+00:00"))
        elapsed = (datetime.now(UTC) - started).total_seconds()
        remaining = max(0.0, duration - elapsed)
    except (ValueError, OverflowError):
        logger.warning("get_cooldown_remaining: invalid timestamp %r for agent %s", completed_at, agent_name)
        return 0.0

    return remaining


def update_availability(agent_name: str, event: str, db_path: str = "") -> str:
    """Update an agent's availability state in the DB based on an event.

    Reads the current state from DB, computes the transition (using workload
    context from the event_log for ``cooldown_expired``), writes the new state
    back, and returns it.

    Args:
        agent_name: Agent's name key.
        event: Trigger event string.
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        New state string.

    Raises:
        ValueError: If the transition is invalid.
    """
    resolved_db = db_path or settings.db_path

    conn = _connect(resolved_db)
    try:
        row = conn.execute(
            "SELECT availability FROM agents WHERE name = ?",
            (agent_name,),
        ).fetchone()
        if row is None:
            logger.warning("update_availability: agent %r not found in DB; defaulting to available", agent_name)
            current = AVAILABLE
        else:
            current = row["availability"] or AVAILABLE

        # Build context for workload-sensitive transitions
        ctx: dict[str, Any] = {}
        if event == EVENT_COOLDOWN_EXPIRED:
            ctx["tasks_completed_last_hour"] = _count_recent_tasks(conn, agent_name)

        new_state = transition(current, event, ctx)

        # Persist new state and update last_task_completed_at on task events
        now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        if event in (EVENT_TASK_COMPLETED, EVENT_TASK_FAILED):
            conn.execute(
                "UPDATE agents SET availability = ?, last_task_completed_at = ? WHERE name = ?",
                (new_state, now_iso, agent_name),
            )
        else:
            conn.execute(
                "UPDATE agents SET availability = ? WHERE name = ?",
                (new_state, agent_name),
            )
        conn.commit()

        logger.info(
            "availability: agent=%s %s→%s (event=%s)",
            agent_name,
            current,
            new_state,
            event,
        )
        return new_state
    finally:
        conn.close()


def _count_recent_tasks(conn: sqlite3.Connection, agent_name: str) -> int:
    """Count task_completed/task_failed events for agent in the last hour (uses open conn)."""
    one_hour_ago = (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")
    row = conn.execute(
        """SELECT COUNT(*) AS cnt
             FROM event_log
            WHERE agent_id = ?
              AND event_type IN ('task_completed', 'task_failed')
              AND timestamp >= ?""",
        (agent_name, one_hour_ago),
    ).fetchone()
    return row["cnt"] if row else 0


# ---------------------------------------------------------------------------
# Cooldown percentage helper (for PixiJS arc rendering)
# ---------------------------------------------------------------------------


def get_cooldown_pct(agent_name: str, db_path: str = "") -> float:
    """Return cooldown as fraction 0.0-1.0 (1.0 = just entered state, 0.0 = expired).

    Used by the dashboard to compute the ``cooldown_pct`` field for PixiJS arc rendering.

    Args:
        agent_name: Agent's name key.
        db_path: Path to the SQLite database.  Defaults to settings.db_path.

    Returns:
        Float in [0.0, 1.0].  0.0 if not in a cooldown state.
    """
    resolved_db = db_path or settings.db_path

    try:
        conn = _connect(resolved_db)
        try:
            row = conn.execute(
                "SELECT availability, last_task_completed_at FROM agents WHERE name = ?",
                (agent_name,),
            ).fetchone()
        finally:
            conn.close()
    except Exception:
        return 0.0

    if row is None:
        return 0.0

    state: str = row["availability"] or AVAILABLE
    completed_at: str | None = row["last_task_completed_at"]

    if state not in (RETURNING, RESTING) or not completed_at:
        return 0.0

    duration = (
        settings.agent_returning_duration_seconds if state == RETURNING else settings.agent_rest_duration_seconds
    )
    if duration <= 0:
        return 0.0

    try:
        started = datetime.fromisoformat(completed_at.replace("Z", "+00:00"))
        elapsed = (datetime.now(UTC) - started).total_seconds()
        remaining = max(0.0, duration - elapsed)
        return min(1.0, remaining / duration)
    except (ValueError, OverflowError):
        return 0.0

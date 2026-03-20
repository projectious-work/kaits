"""Append-only event log — immutable event store for agent execution audit trail (DEC-026).

Every significant action in kaits is recorded as an event: task lifecycle
transitions, heartbeat ticks, LLM calls, tool invocations, human reviews.
Events are never deleted or updated — the log is append-only.

The event log serves three purposes:
1. Audit trail — full history of what every agent did, when, and why
2. Deterministic replay — reconstruct state by replaying events for a task
3. Materialized views — generate human-readable summaries (DECISIONS.md, STANDUPS.md)
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# Event types — every distinct action gets a type string
# ---------------------------------------------------------------------------

# Task lifecycle
EVENT_TASK_CREATED = "task_created"
EVENT_TASK_UPDATED = "task_updated"
EVENT_TASK_ASSIGNED = "task_assigned"
EVENT_TASK_STARTED = "task_started"
EVENT_TASK_COMPLETED = "task_completed"
EVENT_TASK_FAILED = "task_failed"
EVENT_TASK_PAUSED = "task_paused"

# Human review (DEC-026)
EVENT_REVIEW_REQUESTED = "human_review_requested"
EVENT_REVIEW_COMPLETED = "human_review_completed"

# Heartbeat (BACK-046)
EVENT_HEARTBEAT_TICK = "heartbeat_tick"
EVENT_HEARTBEAT_OK = "heartbeat_ok"

# LLM interaction
# EVENT_LLM_RESPONSE payload keys: model, input_tokens, output_tokens, cost_usd
EVENT_LLM_CALL = "llm_call"
EVENT_LLM_RESPONSE = "llm_response"

# Tool use
EVENT_TOOL_CALL = "tool_call"
EVENT_TOOL_RESULT = "tool_result"

# Agent lifecycle
EVENT_AGENT_CREATED = "agent_created"
EVENT_AGENT_UPDATED = "agent_updated"

# Agent-to-agent handoff (BACK-023)
EVENT_HANDOFF_CREATED = "handoff_created"
EVENT_HANDOFF_ACCEPTED = "handoff_accepted"
EVENT_HANDOFF_REJECTED = "handoff_rejected"

# Budget (BACK-061)
EVENT_BUDGET_ALERT = "budget_alert"

# Process templates (BACK-055)
EVENT_TEMPLATE_APPLIED = "template_applied"

# Feedback (BACK-064)
EVENT_FEEDBACK_POSITIVE = "feedback_positive"
EVENT_FEEDBACK_NEGATIVE = "feedback_negative"

# Security sandbox (BACK-073)
EVENT_SANDBOX_ALLOWED = "sandbox_allowed"
EVENT_SANDBOX_DENIED = "sandbox_denied"
EVENT_SANDBOX_VIOLATION = "sandbox_violation"

# Degradation (BACK-079)
EVENT_AGENT_DEGRADED = "agent_degraded"
EVENT_AGENT_RECOVERED = "agent_recovered"

# System
EVENT_SYSTEM = "system"

# Trigger lifecycle (BACK-053)
EVENT_TRIGGER_FIRED = "trigger_fired"
EVENT_TRIGGER_COMPLETED = "trigger_completed"
EVENT_TRIGGER_FAILED = "trigger_failed"

ALL_EVENT_TYPES = (
    EVENT_TASK_CREATED,
    EVENT_TASK_UPDATED,
    EVENT_TASK_ASSIGNED,
    EVENT_TASK_STARTED,
    EVENT_TASK_COMPLETED,
    EVENT_TASK_FAILED,
    EVENT_TASK_PAUSED,
    EVENT_REVIEW_REQUESTED,
    EVENT_REVIEW_COMPLETED,
    EVENT_HEARTBEAT_TICK,
    EVENT_HEARTBEAT_OK,
    EVENT_LLM_CALL,
    EVENT_LLM_RESPONSE,
    EVENT_TOOL_CALL,
    EVENT_TOOL_RESULT,
    EVENT_AGENT_CREATED,
    EVENT_AGENT_UPDATED,
    EVENT_HANDOFF_CREATED,
    EVENT_HANDOFF_ACCEPTED,
    EVENT_HANDOFF_REJECTED,
    EVENT_SYSTEM,
    EVENT_TRIGGER_FIRED,
    EVENT_TRIGGER_COMPLETED,
    EVENT_TRIGGER_FAILED,
    EVENT_BUDGET_ALERT,
    EVENT_TEMPLATE_APPLIED,
    EVENT_FEEDBACK_POSITIVE,
    EVENT_FEEDBACK_NEGATIVE,
    EVENT_SANDBOX_ALLOWED,
    EVENT_SANDBOX_DENIED,
    EVENT_SANDBOX_VIOLATION,
    EVENT_AGENT_DEGRADED,
    EVENT_AGENT_RECOVERED,
)


# ---------------------------------------------------------------------------
# Event dataclass
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Event:
    """An immutable event in the append-only log."""

    event_type: str
    source: str  # who produced this event (agent name, "human", "system")
    payload: dict[str, Any] = field(default_factory=dict)
    task_id: int | None = None  # associated task (if any)
    agent_id: str = ""  # associated agent name (if any)
    timestamp: str = ""  # ISO-8601 UTC, set on persist
    id: int | None = None  # DB primary key, set on persist


def event_from_db_row(row: sqlite3.Row) -> Event:
    """Reconstruct an Event from a sqlite3.Row."""
    return Event(
        id=row["id"],
        event_type=row["event_type"],
        source=row["source"],
        agent_id=row["agent_id"],
        task_id=row["task_id"],
        payload=json.loads(row["payload"]) if row["payload"] else {},
        timestamp=row["timestamp"],
    )


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

EVENT_LOG_SCHEMA = """\
CREATE TABLE IF NOT EXISTS event_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    event_type TEXT    NOT NULL,
    source     TEXT    NOT NULL,
    agent_id   TEXT    NOT NULL DEFAULT '',
    task_id    INTEGER,
    payload    TEXT    NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_event_log_type ON event_log(event_type);
CREATE INDEX IF NOT EXISTS idx_event_log_source ON event_log(source);
CREATE INDEX IF NOT EXISTS idx_event_log_agent ON event_log(agent_id);
CREATE INDEX IF NOT EXISTS idx_event_log_task ON event_log(task_id);
CREATE INDEX IF NOT EXISTS idx_event_log_timestamp ON event_log(timestamp);
"""


# ---------------------------------------------------------------------------
# Operations — append-only, no update, no delete
# ---------------------------------------------------------------------------


def _connect(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with WAL mode and row factory."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_event_log(db_path: str = "kaits.db") -> None:
    """Create the event_log table if it does not exist. Idempotent."""
    conn = _connect(db_path)
    try:
        conn.executescript(EVENT_LOG_SCHEMA)
    finally:
        conn.close()


def append_event(
    event_type: str,
    source: str,
    payload: dict[str, Any] | None = None,
    task_id: int | None = None,
    agent_id: str = "",
    db_path: str = "kaits.db",
) -> Event:
    """Append a single event to the log. Returns the persisted Event with id and timestamp."""
    conn = _connect(db_path)
    try:
        cursor = conn.execute(
            """INSERT INTO event_log (event_type, source, agent_id, task_id, payload)
               VALUES (?, ?, ?, ?, ?)""",
            (event_type, source, agent_id, task_id, json.dumps(payload or {})),
        )
        conn.commit()
        event_id = cursor.lastrowid
        # Read back to get the DB-generated timestamp
        row = conn.execute("SELECT * FROM event_log WHERE id = ?", (event_id,)).fetchone()
        return event_from_db_row(row)
    finally:
        conn.close()


def load_events_by_task(task_id: int, db_path: str = "kaits.db") -> list[Event]:
    """Load all events for a task, ordered chronologically."""
    conn = _connect(db_path)
    try:
        cursor = conn.execute(
            "SELECT * FROM event_log WHERE task_id = ? ORDER BY id ASC",
            (task_id,),
        )
        return [event_from_db_row(row) for row in cursor]
    finally:
        conn.close()


def load_events_by_agent(agent_id: str, db_path: str = "kaits.db") -> list[Event]:
    """Load all events for an agent, ordered chronologically."""
    conn = _connect(db_path)
    try:
        cursor = conn.execute(
            "SELECT * FROM event_log WHERE agent_id = ? ORDER BY id ASC",
            (agent_id,),
        )
        return [event_from_db_row(row) for row in cursor]
    finally:
        conn.close()


def load_events_by_type(
    event_type: str,
    limit: int = 100,
    db_path: str = "kaits.db",
) -> list[Event]:
    """Load recent events of a given type."""
    conn = _connect(db_path)
    try:
        cursor = conn.execute(
            "SELECT * FROM event_log WHERE event_type = ? ORDER BY id DESC LIMIT ?",
            (event_type, limit),
        )
        return list(reversed([event_from_db_row(row) for row in cursor]))
    finally:
        conn.close()


def load_events_since(
    since: str,
    db_path: str = "kaits.db",
) -> list[Event]:
    """Load all events after a given ISO-8601 timestamp."""
    conn = _connect(db_path)
    try:
        cursor = conn.execute(
            "SELECT * FROM event_log WHERE timestamp > ? ORDER BY id ASC",
            (since,),
        )
        return [event_from_db_row(row) for row in cursor]
    finally:
        conn.close()


def load_recent_events(
    limit: int = 50,
    db_path: str = "kaits.db",
) -> list[Event]:
    """Load the most recent events across all agents/tasks."""
    conn = _connect(db_path)
    try:
        cursor = conn.execute(
            "SELECT * FROM event_log ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        return list(reversed([event_from_db_row(row) for row in cursor]))
    finally:
        conn.close()


def count_events(
    event_type: str | None = None,
    task_id: int | None = None,
    agent_id: str | None = None,
    db_path: str = "kaits.db",
) -> int:
    """Count events matching optional filters."""
    conn = _connect(db_path)
    try:
        conditions: list[str] = []
        params: list[Any] = []
        if event_type is not None:
            conditions.append("event_type = ?")
            params.append(event_type)
        if task_id is not None:
            conditions.append("task_id = ?")
            params.append(task_id)
        if agent_id is not None:
            conditions.append("agent_id = ?")
            params.append(agent_id)
        where = " AND ".join(conditions) if conditions else "1=1"
        row = conn.execute(f"SELECT COUNT(*) FROM event_log WHERE {where}", params).fetchone()
        return row[0]
    finally:
        conn.close()


def replay_task_events(task_id: int, db_path: str = "kaits.db") -> list[dict[str, Any]]:
    """Replay all events for a task as a list of dicts (for deterministic reconstruction).

    Returns events in chronological order with full payload, suitable for
    rebuilding task state or generating a human-readable task history.
    """
    events = load_events_by_task(task_id, db_path)
    return [
        {
            "id": e.id,
            "timestamp": e.timestamp,
            "event_type": e.event_type,
            "source": e.source,
            "agent_id": e.agent_id,
            "payload": e.payload,
        }
        for e in events
    ]

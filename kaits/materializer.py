"""Event log materializer — generate human-readable summaries from events (BACK-050, DEC-026).

Reads recent events from the append-only event log (BACK-043) and produces
structured markdown summaries. The materializer generates text only; it does
NOT write to context files. Those are managed by the human/PM.

Three summary types:
- task_summary: task activity (status changes, assignments, completions)
- agent_activity: heartbeat ticks, LLM calls, tool use
- standup: what happened / blocked / next — suitable for a standup update
"""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from typing import Any

from kaits.config import settings
from kaits.event_log import (
    EVENT_AGENT_CREATED,
    EVENT_AGENT_UPDATED,
    EVENT_HEARTBEAT_OK,
    EVENT_HEARTBEAT_TICK,
    EVENT_LLM_CALL,
    EVENT_LLM_RESPONSE,
    EVENT_REVIEW_COMPLETED,
    EVENT_REVIEW_REQUESTED,
    EVENT_TASK_ASSIGNED,
    EVENT_TASK_COMPLETED,
    EVENT_TASK_CREATED,
    EVENT_TASK_FAILED,
    EVENT_TASK_PAUSED,
    EVENT_TASK_STARTED,
    EVENT_TASK_UPDATED,
    EVENT_TOOL_CALL,
    EVENT_TOOL_RESULT,
    Event,
    load_events_since,
)

# Epoch sentinel — returned when sync state has never been set
_EPOCH = "1970-01-01T00:00:00.000Z"

# ---------------------------------------------------------------------------
# sync_state table helpers
# ---------------------------------------------------------------------------

_SYNC_STATE_SCHEMA = """\
CREATE TABLE IF NOT EXISTS sync_state (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
);
"""

_SYNC_KEY = "last_sync"


def _connect(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with WAL mode and row factory."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_sync_state(db_path: str = settings.db_path) -> None:
    """Create sync_state table if not exists. Columns: key TEXT PRIMARY KEY, value TEXT."""
    conn = _connect(db_path)
    try:
        conn.executescript(_SYNC_STATE_SCHEMA)
    finally:
        conn.close()


def get_last_sync(db_path: str = settings.db_path) -> str:
    """Get the last sync timestamp (ISO-8601). Returns epoch if never synced."""
    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT value FROM sync_state WHERE key = ?", (_SYNC_KEY,)).fetchone()
        if row is None:
            return _EPOCH
        return row["value"] if row["value"] else _EPOCH
    finally:
        conn.close()


def set_last_sync(timestamp: str, db_path: str = settings.db_path) -> None:
    """Update the last sync timestamp."""
    conn = _connect(db_path)
    try:
        conn.execute(
            "INSERT INTO sync_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (_SYNC_KEY, timestamp),
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Task title helper — look up title from DB when available in payload
# ---------------------------------------------------------------------------


def _task_label(event: Event, db_path: str) -> str:
    """Return a human-readable label for the task associated with an event."""
    title = event.payload.get("title", "")
    if title:
        return f'"{title}" (#{event.task_id})'
    if event.task_id is not None:
        # Try to look up from tasks table
        conn = _connect(db_path)
        try:
            row = conn.execute("SELECT title FROM tasks WHERE id = ?", (event.task_id,)).fetchone()
            if row:
                return f'"{row["title"]}" (#{event.task_id})'
        except sqlite3.DatabaseError:
            pass
        finally:
            conn.close()
        return f"task #{event.task_id}"
    return "(unknown task)"


# ---------------------------------------------------------------------------
# materialize_task_summary
# ---------------------------------------------------------------------------

# Human-readable labels for task lifecycle event types
_TASK_EVENT_LABELS: dict[str, str] = {
    EVENT_TASK_CREATED: "created",
    EVENT_TASK_UPDATED: "updated",
    EVENT_TASK_ASSIGNED: "assigned",
    EVENT_TASK_STARTED: "started",
    EVENT_TASK_COMPLETED: "completed",
    EVENT_TASK_FAILED: "failed",
    EVENT_TASK_PAUSED: "paused",
    EVENT_REVIEW_REQUESTED: "sent for review",
    EVENT_REVIEW_COMPLETED: "review completed",
}

_TASK_EVENT_TYPES = frozenset(_TASK_EVENT_LABELS.keys())


def materialize_task_summary(events: list[Event], db_path: str = settings.db_path) -> str:
    """Generate a task activity summary from events.

    Groups by task, shows status changes, assignments, completions.
    Format: markdown bullet list.
    """
    task_events: dict[Any, list[Event]] = defaultdict(list)
    for event in events:
        if event.event_type in _TASK_EVENT_TYPES:
            key = event.task_id if event.task_id is not None else "no-task"
            task_events[key].append(event)

    if not task_events:
        return ""

    lines: list[str] = []
    for _task_id, tevents in task_events.items():
        label = _task_label(tevents[0], db_path)
        for e in tevents:
            action = _TASK_EVENT_LABELS.get(e.event_type, e.event_type)
            actor = e.source or "system"
            extras: list[str] = []
            if e.payload.get("status"):
                extras.append(f"status → {e.payload['status']}")
            if e.payload.get("target"):
                extras.append(f"target → {e.payload['target']}")
            if e.payload.get("priority"):
                extras.append(f"priority = {e.payload['priority']}")
            detail = f" ({', '.join(extras)})" if extras else ""
            ts = e.timestamp[:16].replace("T", " ") if e.timestamp else ""
            lines.append(f"- [{ts}] {label} **{action}** by {actor}{detail}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# materialize_agent_activity
# ---------------------------------------------------------------------------

_AGENT_EVENT_TYPES = frozenset(
    [
        EVENT_HEARTBEAT_TICK,
        EVENT_HEARTBEAT_OK,
        EVENT_LLM_CALL,
        EVENT_LLM_RESPONSE,
        EVENT_TOOL_CALL,
        EVENT_TOOL_RESULT,
        EVENT_AGENT_CREATED,
        EVENT_AGENT_UPDATED,
    ]
)


def materialize_agent_activity(events: list[Event]) -> str:
    """Generate agent activity summary from events.

    Shows heartbeat ticks, actions taken, LLM calls.
    Format: markdown bullet list.
    """
    relevant = [e for e in events if e.event_type in _AGENT_EVENT_TYPES]
    if not relevant:
        return ""

    # Aggregate per agent
    agent_lines: dict[str, list[str]] = defaultdict(list)
    for e in relevant:
        agent = e.agent_id or e.source or "system"
        ts = e.timestamp[:16].replace("T", " ") if e.timestamp else ""

        if e.event_type == EVENT_HEARTBEAT_TICK:
            agent_lines[agent].append(f"  - [{ts}] heartbeat tick")
        elif e.event_type == EVENT_HEARTBEAT_OK:
            agent_lines[agent].append(f"  - [{ts}] heartbeat OK")
        elif e.event_type == EVENT_LLM_CALL:
            model = e.payload.get("model", "")
            model_note = f" ({model})" if model else ""
            agent_lines[agent].append(f"  - [{ts}] LLM call{model_note}")
        elif e.event_type == EVENT_LLM_RESPONSE:
            tokens = e.payload.get("tokens", "")
            token_note = f" — {tokens} tokens" if tokens else ""
            agent_lines[agent].append(f"  - [{ts}] LLM response{token_note}")
        elif e.event_type == EVENT_TOOL_CALL:
            tool = e.payload.get("tool", e.payload.get("name", ""))
            tool_note = f" `{tool}`" if tool else ""
            agent_lines[agent].append(f"  - [{ts}] tool call{tool_note}")
        elif e.event_type == EVENT_TOOL_RESULT:
            agent_lines[agent].append(f"  - [{ts}] tool result")
        elif e.event_type == EVENT_AGENT_CREATED:
            name = e.payload.get("name", agent)
            agent_lines[agent].append(f"  - [{ts}] agent created: {name}")
        elif e.event_type == EVENT_AGENT_UPDATED:
            name = e.payload.get("name", agent)
            agent_lines[agent].append(f"  - [{ts}] agent updated: {name}")

    lines: list[str] = []
    for agent, activity in sorted(agent_lines.items()):
        lines.append(f"- **{agent}**")
        lines.extend(activity)

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# materialize_standup
# ---------------------------------------------------------------------------


def materialize_standup(events: list[Event], db_path: str = settings.db_path) -> str:
    """Generate a standup-style summary: what happened, what's blocked, what's next.

    Format: markdown with ## sections.
    """
    # What happened — all task lifecycle events
    task_lines: list[str] = []
    for e in events:
        if e.event_type in _TASK_EVENT_TYPES:
            action = _TASK_EVENT_LABELS.get(e.event_type, e.event_type)
            label = _task_label(e, db_path)
            ts = e.timestamp[:16].replace("T", " ") if e.timestamp else ""
            task_lines.append(f"- [{ts}] {label} {action}")

    # Agent activity summary counts
    agent_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for e in events:
        if e.event_type in _AGENT_EVENT_TYPES:
            agent = e.agent_id or e.source or "system"
            agent_counts[agent][e.event_type] += 1

    agent_lines: list[str] = []
    for agent, counts in sorted(agent_counts.items()):
        ticks = counts.get(EVENT_HEARTBEAT_TICK, 0)
        llm_calls = counts.get(EVENT_LLM_CALL, 0)
        tool_calls = counts.get(EVENT_TOOL_CALL, 0)
        parts: list[str] = []
        if ticks:
            parts.append(f"{ticks} heartbeat tick{'s' if ticks != 1 else ''}")
        if llm_calls:
            parts.append(f"{llm_calls} LLM call{'s' if llm_calls != 1 else ''}")
        if tool_calls:
            parts.append(f"{tool_calls} tool call{'s' if tool_calls != 1 else ''}")
        if parts:
            agent_lines.append(f"- **{agent}**: {', '.join(parts)}")

    # Blocked — tasks in review or failed
    blocked_lines: list[str] = []
    seen_blocked: set[Any] = set()
    for e in events:
        if e.event_type in (EVENT_REVIEW_REQUESTED, EVENT_TASK_FAILED):
            key = (e.task_id, e.event_type)
            if key not in seen_blocked:
                seen_blocked.add(key)
                label = _task_label(e, db_path)
                if e.event_type == EVENT_REVIEW_REQUESTED:
                    blocked_lines.append(f"- {label} awaiting human review")
                else:
                    blocked_lines.append(f"- {label} failed")

    # Next — completed tasks imply follow-ons; paused tasks need resumption
    next_lines: list[str] = []
    seen_next: set[Any] = set()
    for e in events:
        if e.event_type in (EVENT_TASK_COMPLETED, EVENT_TASK_PAUSED):
            key = (e.task_id, e.event_type)
            if key not in seen_next:
                seen_next.add(key)
                label = _task_label(e, db_path)
                if e.event_type == EVENT_TASK_COMPLETED:
                    next_lines.append(f"- Follow up on completed {label}")
                else:
                    next_lines.append(f"- Resume paused {label}")

    # Assemble sections
    sections: list[str] = []

    what_happened = task_lines or agent_lines
    if what_happened:
        sections.append("## What happened")
        if task_lines:
            sections.extend(task_lines)
        if agent_lines:
            sections.append("")
            sections.append("**Agent activity:**")
            sections.extend(agent_lines)

    if blocked_lines:
        if sections:
            sections.append("")
        sections.append("## Blocked / Needs attention")
        sections.extend(blocked_lines)
    else:
        if sections:
            sections.append("")
        sections.append("## Blocked / Needs attention")
        sections.append("- Nothing blocked.")

    if next_lines:
        if sections:
            sections.append("")
        sections.append("## What's next")
        sections.extend(next_lines)
    else:
        if sections:
            sections.append("")
        sections.append("## What's next")
        sections.append("- No suggested next steps from recent events.")

    return "\n".join(sections)


# ---------------------------------------------------------------------------
# run_sync — full sync cycle
# ---------------------------------------------------------------------------


def run_sync(db_path: str = settings.db_path) -> dict[str, str]:
    """Run a full sync cycle.

    Returns dict with keys 'task_summary', 'agent_activity', 'standup'.
    Updates last_sync timestamp after successful materialization.
    """
    import datetime

    # Ensure sync_state table exists
    init_sync_state(db_path)

    last_sync = get_last_sync(db_path)
    events = load_events_since(last_sync, db_path)

    task_summary = materialize_task_summary(events, db_path)
    agent_activity = materialize_agent_activity(events)
    standup = materialize_standup(events, db_path)

    now = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    set_last_sync(now, db_path)

    return {
        "task_summary": task_summary,
        "agent_activity": agent_activity,
        "standup": standup,
    }

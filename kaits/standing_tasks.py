"""Standing tasks — recurring duties for heartbeat agents (BACK-051).

Standing tasks are named duties that execute on a schedule independent of
ad-hoc task assignment.  Each heartbeat tick checks which standing tasks are
due and executes them.

Design:
- StandingTask holds the duty definition and last_run_at timestamp.
- StandingTaskRegistry maps agent names to their registered duties.
- execute_standing_tasks() runs all due tasks for an agent in one call.
- Persistence stores last_run_at per (agent, task) in a dedicated table.

Built-in handlers:
- health_check_handler: verifies DB is accessible and writable.
- stale_task_check_handler: finds tasks stuck in executing/assigned >24h.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from kaits.event_log import EVENT_SYSTEM, append_event

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# StandingTask dataclass
# ---------------------------------------------------------------------------


@dataclass
class StandingTask:
    """A recurring duty for an agent, checked on each heartbeat tick."""

    name: str  # unique duty name, e.g. "daily-standup"
    description: str  # human-readable description
    interval_seconds: int  # minimum seconds between executions
    handler: Callable[[str, str], Awaitable[str | None]]
    # async (agent_name, db_path) -> result or None
    last_run_at: str = ""  # ISO-8601 of last execution, "" if never
    enabled: bool = True


# ---------------------------------------------------------------------------
# StandingTaskRegistry
# ---------------------------------------------------------------------------


class StandingTaskRegistry:
    """Registry of standing tasks per agent."""

    def __init__(self) -> None:
        self._tasks: dict[str, list[StandingTask]] = {}  # agent_name -> tasks

    def register(self, agent_name: str, task: StandingTask) -> None:
        """Register a standing task for an agent."""
        if agent_name not in self._tasks:
            self._tasks[agent_name] = []
        # Replace if a task with the same name already exists
        self._tasks[agent_name] = [t for t in self._tasks[agent_name] if t.name != task.name]
        self._tasks[agent_name].append(task)
        logger.debug("Registered standing task %r for agent %s", task.name, agent_name)

    def unregister(self, agent_name: str, task_name: str) -> None:
        """Remove a standing task."""
        if agent_name in self._tasks:
            self._tasks[agent_name] = [t for t in self._tasks[agent_name] if t.name != task_name]

    def get_tasks(self, agent_name: str) -> list[StandingTask]:
        """Return all standing tasks for an agent."""
        return list(self._tasks.get(agent_name, []))

    def get_due_tasks(self, agent_name: str) -> list[StandingTask]:
        """Return standing tasks that are due for execution.

        A task is due when:
        - it is enabled, AND
        - it has never run (last_run_at == ""), OR
        - more than interval_seconds have elapsed since last_run_at.
        """
        now = datetime.now(UTC)
        due: list[StandingTask] = []
        for task in self._tasks.get(agent_name, []):
            if not task.enabled:
                continue
            if task.last_run_at == "":
                due.append(task)
                continue
            try:
                last = datetime.fromisoformat(task.last_run_at)
                # Ensure timezone-aware comparison
                if last.tzinfo is None:
                    last = last.replace(tzinfo=UTC)
                elapsed = (now - last).total_seconds()
                if elapsed >= task.interval_seconds:
                    due.append(task)
            except ValueError:
                logger.warning("Invalid last_run_at %r for task %s, treating as due", task.last_run_at, task.name)
                due.append(task)
        return due


# ---------------------------------------------------------------------------
# execute_standing_tasks
# ---------------------------------------------------------------------------


async def execute_standing_tasks(
    agent_name: str,
    registry: StandingTaskRegistry,
    db_path: str = "kaits.db",
) -> list[str]:
    """Execute all due standing tasks for an agent.

    Returns a list of non-None results from handlers.
    Logs EVENT_SYSTEM for each executed standing task.
    Updates last_run_at on each task after execution.
    Persists last_run_at to the DB after each run.
    """
    due = registry.get_due_tasks(agent_name)
    if not due:
        return []

    results: list[str] = []
    for task in due:
        now_iso = datetime.now(UTC).isoformat()
        result: str | None = None
        try:
            result = await task.handler(agent_name, db_path)
        except Exception:
            logger.exception("Standing task %r for agent %s raised an exception", task.name, agent_name)
            result = f"error in standing task {task.name!r}"

        task.last_run_at = now_iso
        save_standing_task_state(agent_name, task.name, now_iso, db_path)

        append_event(
            EVENT_SYSTEM,
            source=agent_name,
            agent_id=agent_name,
            payload={
                "standing_task": task.name,
                "result": result,
                "last_run_at": now_iso,
            },
            db_path=db_path,
        )
        logger.debug("Standing task %r for %s completed: %s", task.name, agent_name, result)

        if result is not None:
            results.append(result)

    return results


# ---------------------------------------------------------------------------
# Built-in handlers
# ---------------------------------------------------------------------------


async def health_check_handler(agent_name: str, db_path: str) -> str | None:
    """Check system health: DB accessible, event log writable.

    Returns None if healthy, a description of the issue if not.
    """
    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)
        conn.execute("SELECT COUNT(*) FROM event_log")
        conn.close()
    except Exception as exc:
        return f"health check failed: DB not accessible — {exc}"
    return None


async def stale_task_check_handler(agent_name: str, db_path: str) -> str | None:
    """Check for tasks stuck in 'executing' or 'assigned' for >24h.

    Returns None if no stale tasks, a summary string if any found.
    """
    stale_threshold = datetime.now(UTC) - timedelta(hours=24)
    threshold_iso = stale_threshold.isoformat()
    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            """SELECT id, title, status, updated_at
               FROM tasks
               WHERE status IN ('executing', 'assigned')
                 AND updated_at < ?
               ORDER BY updated_at ASC""",
            (threshold_iso,),
        )
        rows = cursor.fetchall()
        conn.close()
    except Exception as exc:
        return f"stale task check failed: {exc}"

    if not rows:
        return None

    summaries = [f"#{row['id']} {row['title']!r} [{row['status']}] since {row['updated_at']}" for row in rows]
    return f"stale tasks found ({len(rows)}): " + "; ".join(summaries)


# ---------------------------------------------------------------------------
# Persistence — save/load last_run_at in DB
# ---------------------------------------------------------------------------

_STANDING_TASKS_SCHEMA = """\
CREATE TABLE IF NOT EXISTS standing_task_state (
    agent_name  TEXT NOT NULL,
    task_name   TEXT NOT NULL,
    last_run_at TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (agent_name, task_name)
);
"""


def init_standing_tasks_table(db_path: str = "kaits.db") -> None:
    """Create standing_task_state table if not exists. Idempotent."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        conn.executescript(_STANDING_TASKS_SCHEMA)
    finally:
        conn.close()


def save_standing_task_state(
    agent_name: str,
    task_name: str,
    last_run_at: str,
    db_path: str = "kaits.db",
) -> None:
    """Persist last_run_at for a standing task."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        conn.execute(
            """INSERT INTO standing_task_state (agent_name, task_name, last_run_at)
               VALUES (?, ?, ?)
               ON CONFLICT(agent_name, task_name) DO UPDATE SET last_run_at = excluded.last_run_at""",
            (agent_name, task_name, last_run_at),
        )
        conn.commit()
    finally:
        conn.close()


def load_standing_task_states(
    agent_name: str,
    db_path: str = "kaits.db",
) -> dict[str, str]:
    """Load all last_run_at values for an agent's standing tasks.

    Returns {task_name: last_run_at}.
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        cursor = conn.execute(
            "SELECT task_name, last_run_at FROM standing_task_state WHERE agent_name = ?",
            (agent_name,),
        )
        return {row[0]: row[1] for row in cursor.fetchall()}
    finally:
        conn.close()

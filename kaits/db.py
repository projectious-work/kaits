"""SQLite persistence layer — raw stdlib sqlite3, no ORM.

Provides conversation history and agent storage for kaits. Each function
opens its own connection (safe for asyncio.to_thread usage).
"""

import contextlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kaits.agents import AgentDefinition, agent_from_db_row, agent_to_db_row, load_all_agents
from kaits.tasks import TaskDefinition, task_from_db_row, task_to_db_row


@dataclass
class Message:
    """A single persisted chat message."""

    id: int
    agent: str
    role: str  # "user" | "assistant"
    content: str
    created_at: str  # ISO-8601 UTC


_SCHEMA = """\
CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    agent      TEXT    NOT NULL,
    role       TEXT    NOT NULL CHECK(role IN ('user', 'assistant')),
    content    TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_messages_agent ON messages(agent);

CREATE TABLE IF NOT EXISTS agents (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL UNIQUE,
    created_at      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    role            TEXT    NOT NULL,
    goal            TEXT    NOT NULL,
    system_prompt   TEXT    NOT NULL DEFAULT '',
    level           TEXT    NOT NULL DEFAULT 'junior'
                            CHECK(level IN ('junior', 'mid', 'senior', 'principal')),
    xp              INTEGER NOT NULL DEFAULT 0 CHECK(xp >= 0),
    skills          TEXT    NOT NULL DEFAULT '[]',
    tools           TEXT    NOT NULL DEFAULT '[]',
    autonomy        TEXT    NOT NULL DEFAULT 'supervised'
                            CHECK(autonomy IN ('supervised', 'guided', 'autonomous')),
    model_provider  TEXT    NOT NULL DEFAULT 'anthropic',
    model_name      TEXT    NOT NULL DEFAULT 'claude-haiku-4-5-20251001',
    model_base_url  TEXT,
    traits          TEXT    NOT NULL DEFAULT '',
    dispositions    TEXT    NOT NULL DEFAULT '',
    guidelines      TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_agents_name ON agents(name);

CREATE TRIGGER IF NOT EXISTS agents_updated_at
    AFTER UPDATE ON agents
    FOR EACH ROW
BEGIN
    UPDATE agents SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = OLD.id;
END;

CREATE TABLE IF NOT EXISTS tasks (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    title               TEXT    NOT NULL,
    goal                TEXT    NOT NULL,
    assignee            TEXT    NOT NULL DEFAULT '',
    priority            TEXT    NOT NULL DEFAULT 'medium'
                                CHECK(priority IN ('low', 'medium', 'high', 'critical')),
    status              TEXT    NOT NULL DEFAULT 'created'
                                CHECK(status IN ('created', 'assigned', 'running', 'paused', 'completed', 'failed')),
    parent_id           INTEGER REFERENCES tasks(id),
    context             TEXT    NOT NULL DEFAULT '',
    acceptance_criteria TEXT    NOT NULL DEFAULT '',
    created_at          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assignee);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_parent ON tasks(parent_id);

CREATE TRIGGER IF NOT EXISTS tasks_updated_at
    AFTER UPDATE ON tasks
    FOR EACH ROW
BEGIN
    UPDATE tasks SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = OLD.id;
END;
"""


@contextlib.contextmanager
def _connect(db_path: str) -> Any:
    """Open a SQLite connection with WAL mode and row factory."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: str = "kaits.db") -> None:
    """Create tables and indexes if they do not exist. Idempotent."""
    with _connect(db_path) as conn:
        conn.executescript(_SCHEMA)


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------


def save_message(agent: str, role: str, content: str, db_path: str = "kaits.db") -> None:
    """Insert one message row."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO messages (agent, role, content) VALUES (?, ?, ?)",
            (agent, role, content),
        )
        conn.commit()


def load_histories(db_path: str = "kaits.db") -> dict[str, list[dict[str, str]]]:
    """Load all messages grouped by agent, ordered by insertion.

    Returns the same shape as ChatState.histories:
    {agent_name: [{"role": "...", "content": "..."}, ...]}
    """
    histories: dict[str, list[dict[str, str]]] = {}
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT agent, role, content FROM messages ORDER BY id ASC")
        for row in cursor:
            agent = row["agent"]
            if agent not in histories:
                histories[agent] = []
            histories[agent].append({"role": row["role"], "content": row["content"]})
    return histories


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------


def save_agent(agent: AgentDefinition, db_path: str = "kaits.db") -> int:
    """Insert or update an agent. Returns the agent's DB id."""
    row = agent_to_db_row(agent)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO agents (name, role, goal, system_prompt, level, xp,
                                   skills, tools, autonomy, model_provider,
                                   model_name, model_base_url, traits,
                                   dispositions, guidelines)
               VALUES (:name, :role, :goal, :system_prompt, :level, :xp,
                       :skills, :tools, :autonomy, :model_provider,
                       :model_name, :model_base_url, :traits,
                       :dispositions, :guidelines)
               ON CONFLICT(name) DO UPDATE SET
                   role=excluded.role, goal=excluded.goal,
                   system_prompt=excluded.system_prompt, level=excluded.level,
                   xp=excluded.xp, skills=excluded.skills, tools=excluded.tools,
                   autonomy=excluded.autonomy, model_provider=excluded.model_provider,
                   model_name=excluded.model_name, model_base_url=excluded.model_base_url,
                   traits=excluded.traits, dispositions=excluded.dispositions,
                   guidelines=excluded.guidelines""",
            row,
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]


def load_agent_by_name(name: str, db_path: str = "kaits.db") -> AgentDefinition | None:
    """Load a single agent by name. Returns None if not found."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM agents WHERE name = ?", (name,))
        row = cursor.fetchone()
        if row is None:
            return None
        return agent_from_db_row(row)


def load_all_agents_from_db(db_path: str = "kaits.db") -> dict[str, AgentDefinition]:
    """Load all agents from the DB, keyed by name."""
    agents: dict[str, AgentDefinition] = {}
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM agents ORDER BY name ASC")
        for row in cursor:
            agent = agent_from_db_row(row)
            agents[agent.name] = agent
    return agents


def delete_agent(name: str, db_path: str = "kaits.db") -> bool:
    """Delete an agent by name. Returns True if a row was deleted."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM agents WHERE name = ?", (name,))
        conn.commit()
        return cursor.rowcount > 0


def seed_agents_from_yaml(db_path: str = "kaits.db", agents_dir: Path | None = None) -> int:
    """Seed the agents table from YAML files if the table is empty.

    Returns the number of agents seeded.
    """
    with _connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM agents").fetchone()[0]
        if count > 0:
            return 0
    # Table is empty — load from YAML and persist
    yaml_agents = load_all_agents(agents_dir)
    for agent in yaml_agents.values():
        save_agent(agent, db_path)
    return len(yaml_agents)


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------


def save_task(task: TaskDefinition, db_path: str = "kaits.db") -> int:
    """Insert a new task. Returns the task's DB id."""
    row = task_to_db_row(task)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO tasks (title, goal, assignee, priority, status,
                                  parent_id, context, acceptance_criteria)
               VALUES (:title, :goal, :assignee, :priority, :status,
                       :parent_id, :context, :acceptance_criteria)""",
            row,
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]


def update_task(task_id: int, updates: dict[str, Any], db_path: str = "kaits.db") -> bool:
    """Update specific fields on a task. Returns True if a row was updated.

    Only the keys present in ``updates`` are changed. Valid keys match
    TaskDefinition field names (title, goal, assignee, priority, status,
    parent_id, context, acceptance_criteria).
    """
    allowed = {"title", "goal", "assignee", "priority", "status", "parent_id", "context", "acceptance_criteria"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return False
    set_clause = ", ".join(f"{k} = :{k}" for k in filtered)
    filtered["id"] = task_id
    with _connect(db_path) as conn:
        cursor = conn.execute(f"UPDATE tasks SET {set_clause} WHERE id = :id", filtered)  # noqa: S608
        conn.commit()
        return cursor.rowcount > 0


def load_task(task_id: int, db_path: str = "kaits.db") -> TaskDefinition | None:
    """Load a single task by ID. Returns None if not found."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        if row is None:
            return None
        return task_from_db_row(row)


def load_all_tasks(db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks ordered by creation time (newest first)."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks ORDER BY created_at DESC")
        return [task_from_db_row(row) for row in cursor]


def load_tasks_by_assignee(assignee: str, db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks assigned to a specific agent."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks WHERE assignee = ? ORDER BY created_at DESC", (assignee,))
        return [task_from_db_row(row) for row in cursor]


def load_tasks_by_status(status: str, db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks with a given status."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC", (status,))
        return [task_from_db_row(row) for row in cursor]


def delete_task(task_id: int, db_path: str = "kaits.db") -> bool:
    """Delete a task by ID. Returns True if a row was deleted."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cursor.rowcount > 0

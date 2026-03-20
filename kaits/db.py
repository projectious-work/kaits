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
from kaits.event_log import init_event_log
from kaits.materializer import init_sync_state
from kaits.projects import ProjectDefinition, project_from_db_row, project_to_db_row
from kaits.standing_tasks import init_standing_tasks_table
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
    agent_class     TEXT    NOT NULL DEFAULT 'automation'
                            CHECK(agent_class IN ('automation', 'subscription')),
    model_provider  TEXT    NOT NULL DEFAULT 'anthropic',
    model_name      TEXT    NOT NULL DEFAULT 'claude-haiku-4-5-20251001',
    model_base_url  TEXT,
    department      TEXT    NOT NULL DEFAULT '',
    reports_to      TEXT    NOT NULL DEFAULT '',
    traits          TEXT    NOT NULL DEFAULT '',
    dispositions    TEXT    NOT NULL DEFAULT '',
    guidelines      TEXT    NOT NULL DEFAULT '',
    security_policy   TEXT    NOT NULL DEFAULT '',
    availability      TEXT    NOT NULL DEFAULT 'available',
    last_task_completed_at TEXT DEFAULT NULL,
    capability_scores TEXT    NOT NULL DEFAULT '{}',
    degradation_level INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_agents_name ON agents(name);

CREATE TRIGGER IF NOT EXISTS agents_updated_at
    AFTER UPDATE ON agents
    FOR EACH ROW
BEGIN
    UPDATE agents SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = OLD.id;
END;

CREATE TABLE IF NOT EXISTS projects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    goal        TEXT    NOT NULL,
    description TEXT    NOT NULL DEFAULT '',
    repo_url    TEXT    NOT NULL DEFAULT '',
    status      TEXT    NOT NULL DEFAULT 'active'
                        CHECK(status IN ('active', 'paused', 'completed', 'archived')),
    owner       TEXT    NOT NULL DEFAULT '',
    triggers       TEXT    NOT NULL DEFAULT '',
    budget_cap_usd REAL    NOT NULL DEFAULT 0.0,
    created_at     TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at     TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_owner ON projects(owner);

CREATE TRIGGER IF NOT EXISTS projects_updated_at
    AFTER UPDATE ON projects
    FOR EACH ROW
BEGIN
    UPDATE projects SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = OLD.id;
END;

CREATE TABLE IF NOT EXISTS tasks (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    title                 TEXT    NOT NULL,
    goal                  TEXT    NOT NULL,
    description           TEXT    NOT NULL DEFAULT '',
    acceptance_criteria   TEXT    NOT NULL DEFAULT '',
    context               TEXT    NOT NULL DEFAULT '',
    source                TEXT    NOT NULL DEFAULT '',
    target                TEXT    NOT NULL DEFAULT '',
    requires_human_review INTEGER NOT NULL DEFAULT 0,
    priority              TEXT    NOT NULL DEFAULT 'medium'
                                  CHECK(priority IN ('low', 'medium', 'high', 'critical')),
    status                TEXT    NOT NULL DEFAULT 'draft'
                                  CHECK(status IN ('draft', 'ready', 'assigned', 'in_review',
                                                   'executing', 'paused', 'completed', 'failed')),
    triggers              TEXT    NOT NULL DEFAULT '',
    parent_id             INTEGER REFERENCES tasks(id),
    project_id            INTEGER REFERENCES projects(id),
    requirement_scores    TEXT    NOT NULL DEFAULT '{}',
    created_at            TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at            TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_tasks_source ON tasks(source);
CREATE INDEX IF NOT EXISTS idx_tasks_target ON tasks(target);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_parent ON tasks(parent_id);
CREATE INDEX IF NOT EXISTS idx_tasks_review ON tasks(requires_human_review);
CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks(project_id);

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


def _migrate_agents_add_class(conn: sqlite3.Connection) -> None:
    """Add agent_class column to agents table if missing (DEC-026)."""
    cursor = conn.execute("PRAGMA table_info(agents)")
    columns = {row[1] for row in cursor.fetchall()}
    if "agent_class" in columns or not columns:
        return  # Already has it, or table doesn't exist yet (fresh DB)
    conn.execute("ALTER TABLE agents ADD COLUMN agent_class TEXT NOT NULL DEFAULT 'automation'")
    conn.commit()


def _migrate_projects_add_budget_cap(conn: sqlite3.Connection) -> None:
    """Add budget_cap_usd column to projects table if missing (BACK-061)."""
    cursor = conn.execute("PRAGMA table_info(projects)")
    columns = {row[1] for row in cursor.fetchall()}
    if "budget_cap_usd" in columns or not columns:
        return
    conn.execute("ALTER TABLE projects ADD COLUMN budget_cap_usd REAL NOT NULL DEFAULT 0.0")
    conn.commit()


def _migrate_agents_add_org_fields(conn: sqlite3.Connection) -> None:
    """Add department and reports_to columns to agents table if missing (BACK-054)."""
    cursor = conn.execute("PRAGMA table_info(agents)")
    columns = {row[1] for row in cursor.fetchall()}
    if not columns:
        return  # Table doesn't exist yet (fresh DB)
    if "department" not in columns:
        conn.execute("ALTER TABLE agents ADD COLUMN department TEXT NOT NULL DEFAULT ''")
    if "reports_to" not in columns:
        conn.execute("ALTER TABLE agents ADD COLUMN reports_to TEXT NOT NULL DEFAULT ''")
    conn.commit()


def _migrate_tasks_add_triggers(conn: sqlite3.Connection) -> None:
    """Add triggers column to tasks table if missing (BACK-053)."""
    cursor = conn.execute("PRAGMA table_info(tasks)")
    columns = {row[1] for row in cursor.fetchall()}
    if "triggers" in columns or not columns:
        return  # Already has it, or table doesn't exist yet (fresh DB)
    conn.execute("ALTER TABLE tasks ADD COLUMN triggers TEXT NOT NULL DEFAULT ''")
    conn.commit()


def _migrate_tasks_add_project_id(conn: sqlite3.Connection) -> None:
    """Add project_id column to tasks table if missing (BACK-052)."""
    cursor = conn.execute("PRAGMA table_info(tasks)")
    columns = {row[1] for row in cursor.fetchall()}
    if "project_id" in columns or not columns:
        return  # Already has it, or table doesn't exist yet (fresh DB)
    conn.execute("ALTER TABLE tasks ADD COLUMN project_id INTEGER REFERENCES projects(id)")
    conn.commit()


def _migrate_agents_add_security_policy(conn: sqlite3.Connection) -> None:
    """Add security_policy column to agents table if missing (BACK-073)."""
    cursor = conn.execute("PRAGMA table_info(agents)")
    columns = {row[1] for row in cursor.fetchall()}
    if "security_policy" in columns or not columns:
        return  # Already has it, or table doesn't exist yet (fresh DB)
    conn.execute("ALTER TABLE agents ADD COLUMN security_policy TEXT NOT NULL DEFAULT ''")
    conn.commit()


def _migrate_agents_add_availability(conn: sqlite3.Connection) -> None:
    """Add availability and last_task_completed_at columns to agents table (BACK-078)."""
    cursor = conn.execute("PRAGMA table_info(agents)")
    columns = {row[1] for row in cursor.fetchall()}
    if not columns:
        return  # Table doesn't exist yet (fresh DB)
    if "availability" not in columns:
        conn.execute("ALTER TABLE agents ADD COLUMN availability TEXT NOT NULL DEFAULT 'available'")
    if "last_task_completed_at" not in columns:
        conn.execute("ALTER TABLE agents ADD COLUMN last_task_completed_at TEXT DEFAULT NULL")
    conn.commit()


def _migrate_agents_add_capability_scores(conn: sqlite3.Connection) -> None:
    """Add capability_scores column to agents table if missing (BACK-075)."""
    cursor = conn.execute("PRAGMA table_info(agents)")
    columns = {row[1] for row in cursor.fetchall()}
    if "capability_scores" in columns or not columns:
        return  # Already has it, or table doesn't exist yet (fresh DB)
    conn.execute("ALTER TABLE agents ADD COLUMN capability_scores TEXT NOT NULL DEFAULT '{}'")
    conn.commit()


def _migrate_agents_add_degradation_level(conn: sqlite3.Connection) -> None:
    """Add degradation_level column to agents table if missing (BACK-079)."""
    cursor = conn.execute("PRAGMA table_info(agents)")
    columns = {row[1] for row in cursor.fetchall()}
    if "degradation_level" in columns or not columns:
        return  # Already has it, or table doesn't exist yet (fresh DB)
    conn.execute("ALTER TABLE agents ADD COLUMN degradation_level INTEGER NOT NULL DEFAULT 0")
    conn.commit()


def _migrate_tasks_add_requirement_scores(conn: sqlite3.Connection) -> None:
    """Add requirement_scores column to tasks table if missing (BACK-075)."""
    cursor = conn.execute("PRAGMA table_info(tasks)")
    columns = {row[1] for row in cursor.fetchall()}
    if "requirement_scores" in columns or not columns:
        return  # Already has it, or table doesn't exist yet (fresh DB)
    conn.execute("ALTER TABLE tasks ADD COLUMN requirement_scores TEXT NOT NULL DEFAULT '{}'")
    conn.commit()


def _migrate_tasks_v2(conn: sqlite3.Connection) -> None:
    """Migrate tasks table from v1 (BACK-021) to v2 (DEC-026 unified model).

    Detects v1 schema by checking for 'assignee' column. Migrates data to
    new columns: source, target, description, requires_human_review.
    Maps old statuses to new status flow.
    """
    cursor = conn.execute("PRAGMA table_info(tasks)")
    columns = {row[1] for row in cursor.fetchall()}
    if "assignee" not in columns or "source" in columns:
        return  # Already v2 or fresh DB — nothing to do

    # Add new columns to existing table
    conn.execute("ALTER TABLE tasks ADD COLUMN description TEXT NOT NULL DEFAULT ''")
    conn.execute("ALTER TABLE tasks ADD COLUMN source TEXT NOT NULL DEFAULT ''")
    conn.execute("ALTER TABLE tasks ADD COLUMN target TEXT NOT NULL DEFAULT ''")
    conn.execute("ALTER TABLE tasks ADD COLUMN requires_human_review INTEGER NOT NULL DEFAULT 0")

    # Migrate data: assignee → target, set source to 'human' (best guess)
    conn.execute("UPDATE tasks SET target = assignee, source = 'human'")

    # Map old statuses to new: created→draft, running→executing
    conn.execute("UPDATE tasks SET status = 'draft' WHERE status = 'created'")
    conn.execute("UPDATE tasks SET status = 'executing' WHERE status = 'running'")

    # Drop old assignee column (SQLite requires table rebuild)
    conn.executescript("""
        CREATE TABLE tasks_v2 (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            title                 TEXT    NOT NULL,
            goal                  TEXT    NOT NULL,
            description           TEXT    NOT NULL DEFAULT '',
            acceptance_criteria   TEXT    NOT NULL DEFAULT '',
            context               TEXT    NOT NULL DEFAULT '',
            source                TEXT    NOT NULL DEFAULT '',
            target                TEXT    NOT NULL DEFAULT '',
            requires_human_review INTEGER NOT NULL DEFAULT 0,
            priority              TEXT    NOT NULL DEFAULT 'medium'
                                          CHECK(priority IN ('low', 'medium', 'high', 'critical')),
            status                TEXT    NOT NULL DEFAULT 'draft'
                                          CHECK(status IN ('draft', 'ready', 'assigned', 'in_review',
                                                           'executing', 'paused', 'completed', 'failed')),
            parent_id             INTEGER REFERENCES tasks_v2(id),
            created_at            TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            updated_at            TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        );
        INSERT INTO tasks_v2 (id, title, goal, description, acceptance_criteria, context,
                               source, target, requires_human_review, priority, status,
                               parent_id, created_at, updated_at)
            SELECT id, title, goal, description, acceptance_criteria, context,
                   source, target, requires_human_review, priority, status,
                   parent_id, created_at, updated_at
            FROM tasks;
        DROP TABLE tasks;
        ALTER TABLE tasks_v2 RENAME TO tasks;
    """)
    conn.commit()


def init_db(db_path: str = "kaits.db") -> None:
    """Create tables and indexes if they do not exist. Idempotent.

    Also runs migrations for existing databases (v1 tasks → v2)
    and initializes the event log table.
    """
    with _connect(db_path) as conn:
        _migrate_agents_add_class(conn)
        _migrate_agents_add_org_fields(conn)
        _migrate_agents_add_security_policy(conn)
        _migrate_agents_add_availability(conn)
        _migrate_agents_add_capability_scores(conn)
        _migrate_agents_add_degradation_level(conn)
        _migrate_tasks_v2(conn)
        _migrate_tasks_add_triggers(conn)
        _migrate_tasks_add_project_id(conn)
        _migrate_tasks_add_requirement_scores(conn)
        _migrate_projects_add_budget_cap(conn)
        conn.executescript(_SCHEMA)
    init_event_log(db_path)
    init_sync_state(db_path)
    init_standing_tasks_table(db_path)

    from kaits.budget import init_budget_tables

    init_budget_tables(db_path)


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
                                   skills, tools, autonomy, agent_class,
                                   department, reports_to,
                                   model_provider, model_name, model_base_url,
                                   traits, dispositions, guidelines, security_policy,
                                   capability_scores, degradation_level)
               VALUES (:name, :role, :goal, :system_prompt, :level, :xp,
                       :skills, :tools, :autonomy, :agent_class,
                       :department, :reports_to,
                       :model_provider, :model_name, :model_base_url,
                       :traits, :dispositions, :guidelines, :security_policy,
                       :capability_scores, :degradation_level)
               ON CONFLICT(name) DO UPDATE SET
                   role=excluded.role, goal=excluded.goal,
                   system_prompt=excluded.system_prompt, level=excluded.level,
                   xp=excluded.xp, skills=excluded.skills, tools=excluded.tools,
                   autonomy=excluded.autonomy, agent_class=excluded.agent_class,
                   department=excluded.department, reports_to=excluded.reports_to,
                   model_provider=excluded.model_provider,
                   model_name=excluded.model_name, model_base_url=excluded.model_base_url,
                   traits=excluded.traits, dispositions=excluded.dispositions,
                   guidelines=excluded.guidelines, security_policy=excluded.security_policy,
                   capability_scores=excluded.capability_scores""",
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
            """INSERT INTO tasks (title, goal, description, acceptance_criteria, context,
                                  source, target, requires_human_review,
                                  priority, status, triggers, parent_id, project_id,
                                  requirement_scores)
               VALUES (:title, :goal, :description, :acceptance_criteria, :context,
                       :source, :target, :requires_human_review,
                       :priority, :status, :triggers, :parent_id, :project_id,
                       :requirement_scores)""",
            row,
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]


def update_task(task_id: int, updates: dict[str, Any], db_path: str = "kaits.db") -> bool:
    """Update specific fields on a task. Returns True if a row was updated.

    Only the keys present in ``updates`` are changed. Valid keys match
    TaskDefinition field names.
    """
    allowed = {
        "title",
        "goal",
        "description",
        "acceptance_criteria",
        "context",
        "source",
        "target",
        "requires_human_review",
        "priority",
        "status",
        "triggers",
        "parent_id",
        "project_id",
        "requirement_scores",
    }
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return False
    # Convert bool to int for SQLite
    if "requires_human_review" in filtered:
        filtered["requires_human_review"] = 1 if filtered["requires_human_review"] else 0
    set_clause = ", ".join(f"{k} = :{k}" for k in filtered)
    filtered["id"] = task_id
    with _connect(db_path) as conn:
        cursor = conn.execute(f"UPDATE tasks SET {set_clause} WHERE id = :id", filtered)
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


def load_tasks_by_target(target: str, db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks targeted at a specific agent."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks WHERE target = ? ORDER BY created_at DESC", (target,))
        return [task_from_db_row(row) for row in cursor]


def load_tasks_by_source(source: str, db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks created by a specific source."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks WHERE source = ? ORDER BY created_at DESC", (source,))
        return [task_from_db_row(row) for row in cursor]


def load_tasks_by_status(status: str, db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks with a given status."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC", (status,))
        return [task_from_db_row(row) for row in cursor]


def load_tasks_needing_review(db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks that require human review (DEC-026)."""
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "SELECT * FROM tasks WHERE requires_human_review = 1 AND status IN ('ready', 'in_review') "
            "ORDER BY priority DESC, created_at ASC",
            (),
        )
        return [task_from_db_row(row) for row in cursor]


def delete_task(task_id: int, db_path: str = "kaits.db") -> bool:
    """Delete a task by ID. Returns True if a row was deleted."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        return cursor.rowcount > 0


def load_tasks_by_project(project_id: int, db_path: str = "kaits.db") -> list[TaskDefinition]:
    """Load all tasks belonging to a specific project."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM tasks WHERE project_id = ? ORDER BY created_at DESC", (project_id,))
        return [task_from_db_row(row) for row in cursor]


# ---------------------------------------------------------------------------
# Projects (BACK-052)
# ---------------------------------------------------------------------------


def save_project(project: ProjectDefinition, db_path: str = "kaits.db") -> int:
    """Insert a new project. Returns the project's DB id."""
    row = project_to_db_row(project)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO projects (name, goal, description, repo_url, status, owner, triggers)
               VALUES (:name, :goal, :description, :repo_url, :status, :owner, :triggers)""",
            row,
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]


def load_project(project_id: int, db_path: str = "kaits.db") -> ProjectDefinition | None:
    """Load a single project by ID. Returns None if not found."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        row = cursor.fetchone()
        if row is None:
            return None
        return project_from_db_row(row)


def load_all_projects(db_path: str = "kaits.db") -> list[ProjectDefinition]:
    """Load all projects ordered by creation time (newest first)."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM projects ORDER BY created_at DESC")
        return [project_from_db_row(row) for row in cursor]


def update_project(project_id: int, updates: dict[str, Any], db_path: str = "kaits.db") -> bool:
    """Update specific fields on a project. Returns True if a row was updated."""
    allowed = {"name", "goal", "description", "repo_url", "status", "owner", "triggers", "budget_cap_usd"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return False
    set_clause = ", ".join(f"{k} = :{k}" for k in filtered)
    filtered["id"] = project_id
    with _connect(db_path) as conn:
        cursor = conn.execute(f"UPDATE projects SET {set_clause} WHERE id = :id", filtered)
        conn.commit()
        return cursor.rowcount > 0


def delete_project(project_id: int, db_path: str = "kaits.db") -> bool:
    """Delete a project by ID. Returns True if a row was deleted."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_system_counts(db_path: str = "kaits.db") -> dict[str, int]:
    """Get row counts for all major tables. Used by the settings page."""
    with _connect(db_path) as conn:
        counts: dict[str, int] = {}
        for table in ("agents", "tasks", "event_log", "projects"):
            try:
                row = conn.execute(f"SELECT COUNT(*) as c FROM {table}").fetchone()
                counts[table] = int(row["c"])
            except Exception:
                counts[table] = 0
        return counts

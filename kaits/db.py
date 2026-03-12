"""SQLite persistence layer — raw stdlib sqlite3, no ORM.

Provides conversation history storage for ChatState. Each function
opens its own connection (safe for asyncio.to_thread usage).
"""

import contextlib
import sqlite3
from dataclasses import dataclass
from typing import Any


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

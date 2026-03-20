"""Budget and economics — token cost tracking, budget caps, aggregation (BACK-061).

All cost data lives in event_log payloads (no new cost-specific tables).
Budget caps are stored in a dedicated budgets table.
Aggregation queries use SQLite json_extract on event_log.payload.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from kaits.config import settings

# ---------------------------------------------------------------------------
# Token price table — USD per million tokens
# ---------------------------------------------------------------------------

MODEL_PRICES: dict[str, dict[str, float]] = {
    # Anthropic
    "claude-opus-4-6": {"input": 15.0, "output": 75.0},
    "claude-sonnet-4-6": {"input": 3.0, "output": 15.0},
    "claude-haiku-4-5-20251001": {"input": 0.80, "output": 4.0},
    # OpenAI
    "gpt-4o": {"input": 2.50, "output": 10.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "o1": {"input": 15.0, "output": 60.0},
    "o3-mini": {"input": 1.10, "output": 4.40},
    # Fallback for unknown models
    "default": {"input": 1.0, "output": 4.0},
}

# Apply env override if configured
if settings.token_prices_json:
    try:
        _overrides = json.loads(settings.token_prices_json)
        MODEL_PRICES.update(_overrides)
    except (json.JSONDecodeError, TypeError):
        pass  # silently ignore invalid JSON


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost in USD for a given model and token counts."""
    prices = MODEL_PRICES.get(model, MODEL_PRICES["default"])
    input_cost = (input_tokens / 1_000_000) * prices["input"]
    output_cost = (output_tokens / 1_000_000) * prices["output"]
    return round(input_cost + output_cost, 8)


def make_llm_cost_payload(
    model: str,
    input_tokens: int,
    output_tokens: int,
    agent_id: str = "",
    task_id: int | None = None,
) -> dict[str, Any]:
    """Build an event payload dict with cost data for an LLM response event."""
    return {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": cost_usd(model, input_tokens, output_tokens),
    }


# ---------------------------------------------------------------------------
# Budget cap model
# ---------------------------------------------------------------------------

VALID_SCOPE_TYPES = ("project", "department", "global")
VALID_PERIODS = ("daily", "weekly", "monthly", "total")


@dataclass
class BudgetCap:
    """A budget limit for a scope and period."""

    scope_type: str  # "project" | "department" | "global"
    scope_id: str = ""  # project/department name, or "" for global
    period: str = "monthly"  # "daily" | "weekly" | "monthly" | "total"
    limit_usd: float = 0.0
    alert_pct: int = 80  # warn at this percentage of limit
    id: int | None = None
    created_at: str = ""


def budget_cap_to_db_row(cap: BudgetCap) -> dict[str, Any]:
    return {
        "scope_type": cap.scope_type,
        "scope_id": cap.scope_id,
        "period": cap.period,
        "limit_usd": cap.limit_usd,
        "alert_pct": cap.alert_pct,
    }


def budget_cap_from_db_row(row: Any) -> BudgetCap:
    return BudgetCap(
        id=row["id"],
        scope_type=row["scope_type"],
        scope_id=row["scope_id"],
        period=row["period"],
        limit_usd=float(row["limit_usd"]),
        alert_pct=int(row["alert_pct"]),
        created_at=row["created_at"],
    )


# ---------------------------------------------------------------------------
# DB operations
# ---------------------------------------------------------------------------

_BUDGET_SCHEMA = """\
CREATE TABLE IF NOT EXISTS budget_caps (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    scope_type TEXT    NOT NULL CHECK(scope_type IN ('project', 'department', 'global')),
    scope_id   TEXT    NOT NULL DEFAULT '',
    period     TEXT    NOT NULL CHECK(period IN ('daily', 'weekly', 'monthly', 'total')),
    limit_usd  REAL    NOT NULL CHECK(limit_usd > 0),
    alert_pct  INTEGER NOT NULL DEFAULT 80,
    created_at TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_budget_caps_scope
    ON budget_caps(scope_type, scope_id, period);
"""


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_budget_tables(db_path: str = "kaits.db") -> None:
    """Create budget tables. Idempotent."""
    with _connect(db_path) as conn:
        conn.executescript(_BUDGET_SCHEMA)


def save_budget_cap(cap: BudgetCap, db_path: str = "kaits.db") -> int:
    """Insert or update a budget cap. Returns the row id."""
    row = budget_cap_to_db_row(cap)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """INSERT INTO budget_caps (scope_type, scope_id, period, limit_usd, alert_pct)
               VALUES (:scope_type, :scope_id, :period, :limit_usd, :alert_pct)
               ON CONFLICT(scope_type, scope_id, period) DO UPDATE SET
                   limit_usd=excluded.limit_usd, alert_pct=excluded.alert_pct""",
            row,
        )
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]


def load_budget_caps(db_path: str = "kaits.db") -> list[BudgetCap]:
    """Load all budget caps."""
    with _connect(db_path) as conn:
        cursor = conn.execute("SELECT * FROM budget_caps ORDER BY scope_type, scope_id")
        return [budget_cap_from_db_row(r) for r in cursor]


def delete_budget_cap(cap_id: int, db_path: str = "kaits.db") -> bool:
    """Delete a budget cap by ID."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM budget_caps WHERE id = ?", (cap_id,))
        conn.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Cost aggregation — queries event_log using json_extract
# ---------------------------------------------------------------------------


def _period_start(period: str) -> str:
    """Return ISO-8601 start timestamp for a budget period."""
    now = datetime.now(UTC)
    if period == "daily":
        return now.strftime("%Y-%m-%d")
    if period == "weekly":
        monday = now - timedelta(days=now.weekday())
        return monday.strftime("%Y-%m-%d")
    if period == "monthly":
        return now.strftime("%Y-%m-01")
    return ""  # "total" — no lower bound


def aggregate_costs(
    db_path: str = "kaits.db",
    since: str | None = None,
    agent_id: str | None = None,
) -> dict[str, float]:
    """Aggregate total cost from LLM response events."""
    query = """
        SELECT
            COUNT(*) as call_count,
            COALESCE(SUM(CAST(json_extract(payload, '$.cost_usd') AS REAL)), 0.0) as total_usd,
            COALESCE(SUM(CAST(json_extract(payload, '$.input_tokens') AS INTEGER)), 0) as input_tokens,
            COALESCE(SUM(CAST(json_extract(payload, '$.output_tokens') AS INTEGER)), 0) as output_tokens
        FROM event_log
        WHERE event_type = 'llm_response'
          AND json_extract(payload, '$.cost_usd') IS NOT NULL
    """
    params: list[Any] = []
    if since:
        query += " AND timestamp >= ?"
        params.append(since)
    if agent_id:
        query += " AND agent_id = ?"
        params.append(agent_id)

    conn = _connect(db_path)
    try:
        row = conn.execute(query, params).fetchone()
        return {
            "total_usd": float(row["total_usd"]),
            "call_count": float(row["call_count"]),
            "input_tokens": float(row["input_tokens"]),
            "output_tokens": float(row["output_tokens"]),
        }
    finally:
        conn.close()


def cost_by_agent(db_path: str = "kaits.db", since: str | None = None) -> dict[str, float]:
    """Aggregate cost per agent from LLM response events."""
    query = """
        SELECT
            agent_id,
            COALESCE(SUM(CAST(json_extract(payload, '$.cost_usd') AS REAL)), 0.0) as total_usd
        FROM event_log
        WHERE event_type = 'llm_response'
          AND json_extract(payload, '$.cost_usd') IS NOT NULL
    """
    params: list[Any] = []
    if since:
        query += " AND timestamp >= ?"
        params.append(since)
    query += " GROUP BY agent_id ORDER BY total_usd DESC"

    conn = _connect(db_path)
    try:
        return {row["agent_id"]: float(row["total_usd"]) for row in conn.execute(query, params)}
    finally:
        conn.close()


def cost_trend_daily(db_path: str = "kaits.db", days: int = 14) -> list[dict[str, str]]:
    """Daily cost totals for the last N days."""
    since = (datetime.now(UTC) - timedelta(days=days)).strftime("%Y-%m-%d")
    query = """
        SELECT
            strftime('%Y-%m-%d', timestamp) as day,
            COALESCE(SUM(CAST(json_extract(payload, '$.cost_usd') AS REAL)), 0.0) as total_usd
        FROM event_log
        WHERE event_type = 'llm_response'
          AND json_extract(payload, '$.cost_usd') IS NOT NULL
          AND timestamp >= ?
        GROUP BY day
        ORDER BY day ASC
    """
    conn = _connect(db_path)
    try:
        return [
            {"date": row["day"], "cost_usd": f"{float(row['total_usd']):.4f}"} for row in conn.execute(query, (since,))
        ]
    finally:
        conn.close()


def check_budget_alerts(
    caps: list[BudgetCap],
    db_path: str = "kaits.db",
) -> list[dict[str, str]]:
    """Check all budget caps against actual spend. Returns alert dicts."""
    alerts = []
    for cap in caps:
        since = _period_start(cap.period) or None
        costs = aggregate_costs(db_path, since=since)
        spent = costs["total_usd"]
        if cap.limit_usd <= 0:
            continue
        pct = (spent / cap.limit_usd) * 100
        if pct >= 100:
            status = "critical"
        elif pct >= cap.alert_pct:
            status = "warn"
        else:
            status = "ok"
        scope_label = f"{cap.scope_type}: {cap.scope_id}" if cap.scope_id else cap.scope_type
        alerts.append(
            {
                "scope": scope_label,
                "period": cap.period,
                "spent": f"${spent:.4f}",
                "limit": f"${cap.limit_usd:.2f}",
                "used_pct": str(int(pct)),
                "status": status,
            }
        )
    return alerts

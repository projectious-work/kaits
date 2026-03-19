"""Budget state — cost KPIs, agent spend breakdown, budget alerts (BACK-061)."""

import asyncio
import logging

import reflex as rx

from kaits.budget import (
    BudgetCap,
    aggregate_costs,
    check_budget_alerts,
    cost_by_agent,
    cost_trend_daily,
    init_budget_tables,
    load_budget_caps,
    save_budget_cap,
)
from kaits.config import settings

logger = logging.getLogger(__name__)


def _fmt_cost(usd: float) -> str:
    """Format a USD cost for display."""
    if usd < 0.01:
        return f"${usd:.4f}"
    return f"${usd:.2f}"


class BudgetState(rx.State):
    """Aggregated budget and cost state for the dashboard."""

    # Private data
    _cost_today_usd: float = 0.0
    _cost_week_usd: float = 0.0
    _cost_total_usd: float = 0.0
    _cost_by_agent: dict[str, float] = {}
    _cost_trend: list[dict[str, str]] = []
    _budget_caps: list[BudgetCap] = []
    _budget_alerts: list[dict[str, str]] = []

    # DB path
    _db_path: str = settings.db_path

    # --- Lifecycle ---

    async def on_load(self) -> None:
        """Load cost aggregations and budget caps from DB."""
        await asyncio.to_thread(init_budget_tables, self._db_path)

        from datetime import UTC, datetime, timedelta

        today = datetime.now(UTC).strftime("%Y-%m-%d")
        monday = (datetime.now(UTC) - timedelta(days=datetime.now(UTC).weekday())).strftime("%Y-%m-%d")

        today_costs = await asyncio.to_thread(aggregate_costs, self._db_path, today)
        week_costs = await asyncio.to_thread(aggregate_costs, self._db_path, monday)
        total_costs = await asyncio.to_thread(aggregate_costs, self._db_path)

        self._cost_today_usd = today_costs["total_usd"]
        self._cost_week_usd = week_costs["total_usd"]
        self._cost_total_usd = total_costs["total_usd"]

        self._cost_by_agent = await asyncio.to_thread(cost_by_agent, self._db_path)
        self._cost_trend = await asyncio.to_thread(cost_trend_daily, self._db_path, 14)
        self._budget_caps = await asyncio.to_thread(load_budget_caps, self._db_path)
        self._budget_alerts = await asyncio.to_thread(
            check_budget_alerts, self._budget_caps, self._db_path
        )

    # --- Computed vars ---

    @rx.var
    def kpi_cost_today(self) -> str:
        return _fmt_cost(self._cost_today_usd)

    @rx.var
    def kpi_cost_week(self) -> str:
        return _fmt_cost(self._cost_week_usd)

    @rx.var
    def kpi_cost_total(self) -> str:
        return _fmt_cost(self._cost_total_usd)

    @rx.var
    def cost_by_agent_list(self) -> list[dict[str, str]]:
        """Top 10 agents by cost, descending."""
        sorted_agents = sorted(self._cost_by_agent.items(), key=lambda x: x[1], reverse=True)
        return [
            {"agent": agent, "cost_usd": _fmt_cost(cost)}
            for agent, cost in sorted_agents[:10]
        ]

    @rx.var
    def cost_trend_list(self) -> list[dict[str, str]]:
        return self._cost_trend

    @rx.var
    def budget_alerts(self) -> list[dict[str, str]]:
        return self._budget_alerts

    @rx.var
    def has_alerts(self) -> bool:
        return any(a["status"] != "ok" for a in self._budget_alerts)

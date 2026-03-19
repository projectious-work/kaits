"""Budget panel — cost breakdown and budget alerts for the dashboard (BACK-061)."""

import reflex as rx

from kaits.state.budget import BudgetState


def _cost_agent_row(entry: dict) -> rx.Component:
    """Single row in the agent cost table."""
    return rx.flex(
        rx.text(entry["agent"], size="1", weight="medium", style={"minWidth": "80px"}),
        rx.spacer(),
        rx.text(entry["cost_usd"], size="1", color="var(--violet-11)", style={"fontFamily": "monospace"}),
        spacing="2",
        align="center",
        padding="2px 4px",
    )


def _alert_row(alert: dict) -> rx.Component:
    """Single budget alert row."""
    return rx.flex(
        rx.badge(
            alert["status"],
            color_scheme=rx.match(
                alert["status"],
                ("critical", "red"),
                ("warn", "orange"),
                "green",
            ),
            size="1",
        ),
        rx.text(alert["scope"], size="1", weight="medium"),
        rx.spacer(),
        rx.text(alert["spent"], size="1", color="var(--gray-11)", style={"fontFamily": "monospace"}),
        rx.text("/", size="1", color="var(--gray-9)"),
        rx.text(alert["limit"], size="1", color="var(--gray-10)", style={"fontFamily": "monospace"}),
        spacing="1",
        align="center",
        padding="2px 4px",
    )


def _trend_row(entry: dict) -> rx.Component:
    """Single daily cost trend row."""
    return rx.flex(
        rx.text(entry["date"], size="1", color="var(--gray-10)", style={"fontFamily": "monospace", "minWidth": "80px"}),
        rx.spacer(),
        rx.text(f"${entry['cost_usd']}", size="1", color="var(--violet-11)", style={"fontFamily": "monospace"}),
        spacing="2",
        align="center",
        padding="1px 4px",
    )


def budget_panel() -> rx.Component:
    """Budget summary panel — cost breakdown, alerts, trend."""
    return rx.flex(
        # Cost summary
        rx.flex(
            rx.flex(
                rx.icon("dollar-sign", size=14, color="var(--violet-9)"),
                rx.text("BUDGET", size="1", weight="bold", color="var(--gray-10)"),
                spacing="1",
                align="center",
            ),
            rx.flex(
                rx.flex(
                    rx.text("Today", size="1", color="var(--gray-10)"),
                    rx.text(BudgetState.kpi_cost_today, size="2", weight="bold", color="var(--violet-11)"),
                    spacing="1",
                    align="center",
                ),
                rx.flex(
                    rx.text("Week", size="1", color="var(--gray-10)"),
                    rx.text(BudgetState.kpi_cost_week, size="2", weight="bold"),
                    spacing="1",
                    align="center",
                ),
                rx.flex(
                    rx.text("Total", size="1", color="var(--gray-10)"),
                    rx.text(BudgetState.kpi_cost_total, size="2", weight="bold"),
                    spacing="1",
                    align="center",
                ),
                spacing="3",
            ),
            direction="column",
            spacing="2",
            padding="12px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Cost by agent
        rx.flex(
            rx.text("TOP SPENDERS", size="1", weight="bold", color="var(--gray-10)"),
            rx.cond(
                BudgetState.cost_by_agent_list.length() > 0,
                rx.flex(
                    rx.foreach(BudgetState.cost_by_agent_list, _cost_agent_row),
                    direction="column",
                    spacing="1",
                ),
                rx.text("No cost data yet", size="1", color="var(--gray-9)"),
            ),
            direction="column",
            spacing="2",
            padding="12px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Budget alerts
        rx.cond(
            BudgetState.budget_alerts.length() > 0,
            rx.flex(
                rx.text("BUDGET ALERTS", size="1", weight="bold", color="var(--gray-10)"),
                rx.flex(
                    rx.foreach(BudgetState.budget_alerts, _alert_row),
                    direction="column",
                    spacing="1",
                ),
                direction="column",
                spacing="2",
                padding="12px",
                border_bottom="1px solid var(--gray-5)",
            ),
        ),
        # Cost trend
        rx.cond(
            BudgetState.cost_trend_list.length() > 0,
            rx.flex(
                rx.text("DAILY TREND", size="1", weight="bold", color="var(--gray-10)"),
                rx.flex(
                    rx.foreach(BudgetState.cost_trend_list, _trend_row),
                    direction="column",
                    spacing="0",
                    max_height="150px",
                    overflow_y="auto",
                ),
                direction="column",
                spacing="2",
                padding="12px",
            ),
        ),
        direction="column",
        border="1px solid var(--gray-5)",
        border_radius="var(--radius-3)",
        bg="var(--gray-2)",
        width="100%",
    )

"""KPI metric cards — row of summary statistics for the dashboard header (BACK-060)."""

import reflex as rx

from kaits.state.budget import BudgetState
from kaits.state.dashboard import DashboardState


def _sparkline(points: rx.Var, color: str) -> rx.Component:
    """Tiny SVG sparkline rendered inside a KPI card."""
    return rx.el.svg(
        rx.el.polygon(
            points=points,
            fill="none",
            stroke=f"var(--{color}-8)",
            stroke_width="1.5",
            stroke_linejoin="round",
        ),
        view_box="0 0 60 18",
        width="60",
        height="18",
        style={"opacity": "0.7"},
    )


def _kpi_card(
    label: str,
    value: rx.Var,
    icon_name: str,
    color: str,
    sparkline_points: rx.Var | None = None,
) -> rx.Component:
    """Single KPI metric card with optional sparkline."""
    children = [
        rx.flex(
            rx.icon(icon_name, size=16, color=f"var(--{color}-9)"),
            rx.text(label, size="1", color="var(--gray-11)"),
            spacing="1",
            align="center",
        ),
        rx.text(value, size="5", weight="bold", color=f"var(--{color}-11)"),
    ]
    if sparkline_points is not None:
        children.append(_sparkline(sparkline_points, color))
    return rx.card(
        rx.flex(
            *children,
            direction="column",
            spacing="1",
            align="center",
            padding="8px",
        ),
        size="1",
        style={
            "minWidth": "120px",
            "textAlign": "center",
            "&:hover": {"boxShadow": "0 2px 8px var(--gray-5)", "borderColor": f"var(--{color}-7)"},
            "transition": "box-shadow 0.2s, border-color 0.2s",
        },
    )


def kpi_row() -> rx.Component:
    """Row of 6 KPI cards reading from DashboardState + BudgetState."""
    sparklines = DashboardState.kpi_sparklines
    return rx.flex(
        _kpi_card("Agents", DashboardState.kpi_agent_count, "users", "blue"),
        _kpi_card("Active Tasks", DashboardState.kpi_active_tasks, "activity", "blue"),
        _kpi_card(
            "Done Today",
            DashboardState.kpi_done_today,
            "circle-check",
            "green",
            sparkline_points=sparklines["done"],
        ),
        _kpi_card(
            "Needs Review",
            DashboardState.kpi_needs_review,
            "circle-alert",
            "orange",
        ),
        rx.card(
            rx.flex(
                rx.flex(
                    rx.icon(
                        "heart-pulse",
                        size=16,
                        color=rx.cond(
                            DashboardState.kpi_health == "good",
                            "var(--green-9)",
                            rx.cond(
                                DashboardState.kpi_health == "warn",
                                "var(--orange-9)",
                                "var(--red-9)",
                            ),
                        ),
                    ),
                    rx.text("Health", size="1", color="var(--gray-11)"),
                    spacing="1",
                    align="center",
                ),
                rx.badge(
                    DashboardState.kpi_health_label,
                    color_scheme=DashboardState.kpi_health_color,
                    size="2",
                ),
                direction="column",
                spacing="1",
                align="center",
                padding="8px",
            ),
            size="1",
            style={"minWidth": "120px", "textAlign": "center"},
        ),
        _kpi_card("Cost Today", BudgetState.kpi_cost_today, "dollar-sign", "violet"),
        spacing="3",
        justify="center",
        wrap="wrap",
    )

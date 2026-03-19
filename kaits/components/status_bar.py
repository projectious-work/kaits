"""Bottom status bar — queue depth, events, health indicator (BACK-060)."""

import reflex as rx

from kaits.state.budget import BudgetState
from kaits.state.dashboard import DashboardState


def status_bar() -> rx.Component:
    """Bottom bar showing queue depth, event count, and health dot."""
    return rx.flex(
        rx.flex(
            rx.icon("play", size=12, color="var(--blue-9)"),
            rx.text("1x", size="1", color="var(--blue-11)", weight="bold"),
            rx.text("|", size="1", color="var(--gray-8)"),
            rx.text("Queue:", size="1", color="var(--gray-10)"),
            rx.text(DashboardState.queue_depth, size="1", weight="bold"),
            spacing="1",
            align="center",
        ),
        rx.spacer(),
        rx.flex(
            rx.icon("dollar-sign", size=12, color="var(--violet-9)"),
            rx.text("Cost:", size="1", color="var(--gray-10)"),
            rx.text(BudgetState.kpi_cost_today, size="1", weight="bold", color="var(--violet-11)"),
            spacing="1",
            align="center",
        ),
        rx.spacer(),
        rx.flex(
            rx.text("Events today:", size="1", color="var(--gray-10)"),
            rx.text(DashboardState.total_events_today, size="1", weight="bold"),
            spacing="1",
            align="center",
        ),
        rx.spacer(),
        rx.flex(
            rx.box(
                width="8px",
                height="8px",
                border_radius="50%",
                bg=rx.cond(
                    DashboardState.kpi_health == "good",
                    "var(--green-9)",
                    rx.cond(
                        DashboardState.kpi_health == "warn",
                        "var(--orange-9)",
                        "var(--red-9)",
                    ),
                ),
            ),
            rx.text("All agents OK", size="1", color="var(--gray-10)"),
            spacing="1",
            align="center",
        ),
        align="center",
        padding_x="16px",
        height="36px",
        border_top="1px solid var(--gray-5)",
        bg="var(--gray-2)",
        width="100%",
    )

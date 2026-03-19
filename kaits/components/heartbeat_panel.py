"""Heartbeat monitor + active triggers + run history — right sidebar panel (BACK-060/065)."""

import reflex as rx

from kaits.state.dashboard import DashboardState


def _heartbeat_dot(tick: dict) -> rx.Component:
    """Single dot in the heartbeat sparkline."""
    return rx.box(
        width="8px",
        height="8px",
        border_radius="50%",
        bg=rx.cond(tick["active"] == "true", "var(--green-9)", "var(--gray-7)"),
    )


def _trigger_row(trigger: dict) -> rx.Component:
    """Row showing a recently fired trigger."""
    return rx.flex(
        rx.text(trigger["name"], size="1", weight="bold", color="var(--orange-11)", style={"fontFamily": "monospace"}),
        rx.spacer(),
        rx.badge(trigger["status"], color_scheme="orange", size="1"),
        spacing="2",
        align="center",
        padding="4px",
        border_radius="var(--radius-1)",
        style={
            "&:hover": {"bg": "var(--gray-3)"},
            "transition": "background 0.15s",
        },
    )


def _history_row(run: dict) -> rx.Component:
    """Row showing a past trigger run with status badge."""
    return rx.flex(
        rx.badge(
            run["status"],
            color_scheme=rx.match(
                run["status"],
                ("pass", "green"),
                ("fail", "red"),
                "blue",
            ),
            size="1",
            variant="soft",
        ),
        rx.text(run["name"], size="1", style={"fontFamily": "monospace", "minWidth": "60px"}),
        rx.spacer(),
        rx.text(run["timestamp"], size="1", color="var(--gray-10)", style={"fontFamily": "monospace"}),
        spacing="2",
        align="center",
        padding="2px 4px",
    )


def heartbeat_panel() -> rx.Component:
    """Right sidebar panel — heartbeat dots, active triggers, run history, queue stats."""
    return rx.flex(
        # Heartbeat section
        rx.flex(
            rx.flex(
                rx.icon("heart-pulse", size=14, color="var(--gray-10)"),
                rx.text("HEARTBEAT", size="1", weight="bold", color="var(--gray-10)"),
                spacing="1",
                align="center",
            ),
            rx.flex(
                rx.foreach(DashboardState.heartbeat_ticks, _heartbeat_dot),
                spacing="1",
                align="center",
                padding_y="4px",
            ),
            direction="column",
            spacing="2",
            padding="12px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Queue stats
        rx.flex(
            rx.flex(
                rx.text("Queue", size="1", color="var(--gray-10)"),
                rx.text(DashboardState.queue_depth, size="2", weight="bold"),
                spacing="1",
                align="center",
            ),
            rx.flex(
                rx.text("Events", size="1", color="var(--gray-10)"),
                rx.text(DashboardState.total_events_today, size="2", weight="bold"),
                spacing="1",
                align="center",
            ),
            spacing="4",
            padding="12px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Active triggers
        rx.flex(
            rx.flex(
                rx.icon("zap", size=14, color="var(--orange-9)"),
                rx.text("TRIGGERS", size="1", weight="bold", color="var(--gray-10)"),
                spacing="1",
                align="center",
            ),
            rx.cond(
                DashboardState.active_triggers_list.length() > 0,
                rx.flex(
                    rx.foreach(DashboardState.active_triggers_list, _trigger_row),
                    direction="column",
                    spacing="1",
                ),
                rx.text("No recent triggers", size="1", color="var(--gray-9)", padding="4px"),
            ),
            direction="column",
            spacing="2",
            padding="12px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Trigger run history (BACK-065)
        rx.flex(
            rx.flex(
                rx.icon("history", size=14, color="var(--gray-10)"),
                rx.text("RUN HISTORY", size="1", weight="bold", color="var(--gray-10)"),
                spacing="1",
                align="center",
            ),
            rx.cond(
                DashboardState.trigger_run_history.length() > 0,
                rx.flex(
                    rx.foreach(DashboardState.trigger_run_history, _history_row),
                    direction="column",
                    spacing="1",
                ),
                rx.text("No trigger runs yet", size="1", color="var(--gray-9)", padding="4px"),
            ),
            direction="column",
            spacing="2",
            padding="12px",
        ),
        direction="column",
        border="1px solid var(--gray-5)",
        border_radius="var(--radius-3)",
        bg="var(--gray-2)",
        width="100%",
    )

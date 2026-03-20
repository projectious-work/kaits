"""Live activity feed — color-coded event stream for the dashboard (BACK-060)."""

import reflex as rx

from kaits.state.dashboard import DashboardState


def _feed_row(event: dict) -> rx.Component:
    """Single event row with color-coded left border."""
    return rx.flex(
        rx.box(
            width="3px",
            height="100%",
            min_height="28px",
            bg=rx.match(
                event["color"],
                ("green", "var(--green-9)"),
                ("blue", "var(--blue-9)"),
                ("purple", "var(--purple-9)"),
                ("orange", "var(--orange-9)"),
                ("red", "var(--red-9)"),
                "var(--gray-8)",
            ),
            border_radius="2px",
            flex_shrink="0",
        ),
        rx.text(
            event["timestamp"], size="1", color="var(--gray-10)", style={"fontFamily": "monospace", "minWidth": "60px"}
        ),
        rx.text(event["source"], size="1", weight="medium", style={"minWidth": "80px"}),
        rx.text(event["summary"], size="1", color="var(--gray-11)", flex="1", trim="both"),
        spacing="2",
        align="center",
        padding_y="2px",
        padding_x="4px",
        border_radius="var(--radius-1)",
        style={
            "cursor": "pointer",
            "&:hover": {"bg": "var(--gray-3)"},
            "transition": "background 0.15s",
        },
    )


def activity_feed_panel() -> rx.Component:
    """Scrollable live event feed."""
    return rx.flex(
        rx.flex(
            rx.icon("activity", size=14, color="var(--gray-10)"),
            rx.text("LIVE ACTIVITY", size="1", weight="bold", color="var(--gray-10)"),
            spacing="1",
            align="center",
            padding="8px",
        ),
        rx.flex(
            rx.foreach(DashboardState.activity_feed, _feed_row),
            direction="column",
            spacing="1",
            overflow_y="auto",
            flex="1",
            padding_x="8px",
            padding_bottom="8px",
        ),
        direction="column",
        border="1px solid var(--gray-5)",
        border_radius="var(--radius-3)",
        bg="var(--gray-2)",
        flex="1",
        min_height="200px",
    )

"""Task flow pipeline — horizontal status columns for the dashboard (BACK-060)."""

import reflex as rx

from kaits.state.dashboard import DashboardState


def _pipeline_card(task: dict) -> rx.Component:
    """Compact task card within a pipeline column."""
    return rx.card(
        rx.flex(
            rx.text(task["title"], size="1", weight="bold", trim="both"),
            rx.flex(
                rx.badge(
                    task["priority"],
                    color_scheme=rx.match(
                        task["priority"],
                        ("high", "red"),
                        ("medium", "orange"),
                        ("low", "gray"),
                        "gray",
                    ),
                    size="1",
                    variant="soft",
                ),
                rx.text(task["target"], size="1", color="var(--gray-10)"),
                rx.cond(
                    task["requires_review"] == "True",
                    rx.badge("Review", color_scheme="orange", size="1", variant="outline"),
                    rx.fragment(),
                ),
                spacing="1",
                align="center",
                wrap="wrap",
            ),
            direction="column",
            spacing="1",
        ),
        size="1",
        style={
            "cursor": "pointer",
            "&:hover": {"boxShadow": "0 2px 8px var(--gray-5)", "transform": "translateY(-1px)"},
            "transition": "box-shadow 0.2s, transform 0.2s",
        },
    )


def _flow_chevron() -> rx.Component:
    """Chevron arrow between pipeline columns indicating flow direction."""
    return rx.flex(
        rx.icon("chevron-right", size=16, color="var(--gray-8)"),
        align="center",
        justify="center",
        min_width="20px",
        opacity="0.6",
    )


def _pipeline_column(
    label: str,
    color: str,
    tasks: rx.Var,
    count: rx.Var,
    highlight: bool = False,
) -> rx.Component:
    """A single status column with header badge and scrollable cards."""
    return rx.flex(
        rx.flex(
            rx.text(label, size="2", weight="bold", color=f"var(--{color}-11)"),
            rx.badge(count, color_scheme=color, size="1"),
            spacing="2",
            align="center",
            padding="8px",
            bg=f"var(--{color}-3)" if highlight else "transparent",
            border_radius="var(--radius-2)",
        ),
        rx.flex(
            rx.foreach(tasks, _pipeline_card),
            direction="column",
            spacing="2",
            overflow_y="auto",
            flex="1",
            padding="4px",
        ),
        direction="column",
        spacing="1",
        min_width="180px",
        flex="1",
        # Dashed border for pipeline columns (distinct from solid KPI cards)
        border="1px dashed var(--gray-6)",
        border_radius="var(--radius-3)",
        bg="var(--gray-2)",
        height="100%",
    )


def task_flow_view() -> rx.Component:
    """5-column horizontal pipeline: Draft → Ready → Executing → Review → Done."""
    counts = DashboardState.pipeline_counts
    return rx.flex(
        _pipeline_column("Draft", "gray", DashboardState.pipeline_draft, counts["draft"]),
        _flow_chevron(),
        _pipeline_column("Ready", "blue", DashboardState.pipeline_active, counts["active"]),
        _flow_chevron(),
        _pipeline_column("Executing", "blue", DashboardState.pipeline_executing, counts["executing"], highlight=True),
        _flow_chevron(),
        _pipeline_column("Review", "purple", DashboardState.pipeline_review, counts["review"]),
        _flow_chevron(),
        _pipeline_column("Done", "green", DashboardState.pipeline_done, counts["done"]),
        spacing="1",
        align="stretch",
        height="100%",
        overflow_x="auto",
    )

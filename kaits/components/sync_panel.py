"""Sync panel component — event log materializer UI (BACK-050)."""

from __future__ import annotations

import reflex as rx

from kaits.state.sync import SyncState


def _summary_section(title: str, content: rx.Var[str], empty_msg: str) -> rx.Component:
    """A collapsible section showing a materialized summary."""
    return rx.accordion.root(
        rx.accordion.item(
            header=rx.text(title, size="2", weight="medium"),
            content=rx.cond(
                content != "",
                rx.box(
                    rx.text(content, size="1", white_space="pre-wrap", color_scheme="gray"),
                    padding="8px",
                    bg="var(--gray-2)",
                    border_radius="4px",
                ),
                rx.text(empty_msg, size="1", color_scheme="gray"),
            ),
            value=title,
        ),
        collapsible=True,
        width="100%",
        variant="soft",
    )


def sync_panel() -> rx.Component:
    """Sync panel — shows last sync time, trigger button, and materialized summaries."""
    return rx.card(
        rx.flex(
            # Header row
            rx.flex(
                rx.flex(
                    rx.icon("refresh-cw", size=14),
                    rx.text("Event Log Sync", size="3", weight="bold"),
                    spacing="2",
                    align="center",
                ),
                rx.spacer(),
                rx.button(
                    rx.cond(
                        SyncState.syncing,
                        rx.flex(
                            rx.spinner(size="1"),
                            "Syncing...",
                            spacing="2",
                            align="center",
                        ),
                        rx.flex(
                            rx.icon("play", size=12),
                            "Sync Now",
                            spacing="2",
                            align="center",
                        ),
                    ),
                    on_click=SyncState.run_sync,
                    disabled=SyncState.syncing,
                    size="2",
                    color_scheme="blue",
                    variant="soft",
                ),
                align="center",
                width="100%",
            ),
            # Last synced timestamp
            rx.flex(
                rx.text("Last synced:", size="1", color_scheme="gray"),
                rx.text(SyncState.last_sync_time, size="1", color_scheme="gray", weight="medium"),
                spacing="1",
                align="center",
            ),
            rx.separator(),
            # Results — collapsible sections
            rx.cond(
                SyncState.sync_result.length() > 0,
                rx.flex(
                    _summary_section(
                        "Standup",
                        SyncState.sync_result.get("standup", ""),
                        "No standup summary yet. Run a sync first.",
                    ),
                    _summary_section(
                        "Task Activity",
                        SyncState.sync_result.get("task_summary", ""),
                        "No task activity since last sync.",
                    ),
                    _summary_section(
                        "Agent Activity",
                        SyncState.sync_result.get("agent_activity", ""),
                        "No agent activity since last sync.",
                    ),
                    direction="column",
                    spacing="2",
                    width="100%",
                ),
                rx.text(
                    "Click 'Sync Now' to generate summaries from the event log.",
                    size="2",
                    color_scheme="gray",
                ),
            ),
            direction="column",
            spacing="3",
            width="100%",
        ),
        width="100%",
        padding="16px",
    )

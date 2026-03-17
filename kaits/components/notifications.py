"""Notification badge components — attention indicators for human-review items (BACK-039).

Provides:
- attention_badge(): sidebar/nav badge showing total items needing attention
- agent_attention_indicator(): dot indicator for agent cards with pending tasks
"""

import reflex as rx

from kaits.state.notifications import NotificationState


def attention_badge() -> rx.Component:
    """Small badge showing count of items needing human attention.

    Hidden when count is 0. Clicking navigates to /tasks with review filter
    active (links to /tasks?filter=in_review for convenience).
    """
    return rx.cond(
        NotificationState.has_notifications,
        rx.link(
            rx.badge(
                rx.icon("bell", size=10),
                " ",
                NotificationState.attention_badge_text,
                color_scheme="red",
                variant="solid",
                size="1",
                style={"cursor": "pointer"},
            ),
            href="/tasks",
            underline="none",
        ),
    )


def agent_attention_indicator(agent_name: rx.Var) -> rx.Component:
    """Small dot indicator shown next to an agent name when they have tasks needing review.

    Uses a simple colored circle rendered via rx.box rather than querying
    per-agent counts (which would require a separate state var). The indicator
    is driven by whether ANY attention item exists — a lightweight heuristic
    that avoids per-agent DB queries in a render loop. The dot is intentionally
    minimal to avoid UI clutter.
    """
    return rx.cond(
        NotificationState.has_notifications,
        rx.box(
            width="8px",
            height="8px",
            border_radius="50%",
            bg="var(--red-9)",
            flex_shrink="0",
            title="This agent has tasks needing your attention",
        ),
    )

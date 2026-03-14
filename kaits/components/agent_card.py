"""Agent card component — displays an agent's profile summary."""

import reflex as rx

from kaits.state.chat import ChatState


def agent_card(agent: dict[str, str]) -> rx.Component:
    """A card showing an agent's name, role, level, XP progress, and status."""
    return rx.card(
        rx.flex(
            # Avatar + name + role
            rx.flex(
                rx.avatar(fallback=agent["initials"], size="4"),
                rx.box(
                    rx.heading(agent["name"], size="4"),
                    rx.text(agent["role"], size="2", color_scheme="gray"),
                ),
                spacing="3",
                align="center",
            ),
            # Badges: level, autonomy, status
            rx.flex(
                rx.badge(
                    agent["level"],
                    color_scheme=rx.match(
                        agent["level"],
                        ("junior", "green"),
                        ("mid", "blue"),
                        ("senior", "purple"),
                        "orange",
                    ),
                ),
                rx.badge(agent["autonomy"], variant="outline"),
                rx.badge(
                    agent["status"],
                    color_scheme=rx.cond(agent["status"] == "active", "yellow", "green"),
                ),
                spacing="2",
                wrap="wrap",
            ),
            # XP progress bar
            rx.flex(
                rx.text(
                    rx.text.strong("XP "),
                    agent["xp"],
                    " / ",
                    agent["xp_target"],
                    size="1",
                    color_scheme="gray",
                ),
                rx.progress(
                    value=agent["xp_progress"].to(int),
                    width="100%",
                    size="1",
                    color_scheme=rx.match(
                        agent["level"],
                        ("junior", "green"),
                        ("mid", "blue"),
                        ("senior", "purple"),
                        "orange",
                    ),
                ),
                direction="column",
                spacing="1",
                width="100%",
            ),
            # Goal
            rx.text(agent["goal"], size="2", color_scheme="gray"),
            # Personality preview (show traits if set)
            rx.cond(
                agent["traits"] != "",
                rx.text(
                    rx.text.em(agent["traits"]),
                    size="1",
                    color_scheme="gray",
                    trim="both",
                    style={"max_height": "2.4em", "overflow": "hidden"},
                ),
            ),
            # Skills
            rx.cond(
                agent["skills"] != "",
                rx.text("Skills: ", agent["skills"], size="1", color_scheme="gray"),
            ),
            direction="column",
            spacing="3",
        ),
        cursor="pointer",
        on_click=ChatState.select_agent(agent["name"]),
        _hover={"border_color": "var(--accent-9)"},
        width="100%",
    )

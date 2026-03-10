"""Agent card component — displays an agent's profile summary."""

import reflex as rx

from kaits.state.chat import ChatState


LEVEL_COLORS = {
    "junior": "green",
    "mid": "blue",
    "senior": "purple",
    "principal": "orange",
}


def agent_card(agent: dict[str, str]) -> rx.Component:
    """A card showing an agent's name, role, level, and status."""
    return rx.card(
        rx.flex(
            rx.flex(
                rx.avatar(fallback=agent["name"][0:2].upper(), size="4"),
                rx.box(
                    rx.heading(agent["name"].capitalize(), size="4"),
                    rx.text(agent["role"], size="2", color_scheme="gray"),
                ),
                spacing="3",
                align="center",
            ),
            rx.flex(
                rx.badge(agent["level"], color_scheme=LEVEL_COLORS.get(agent["level"], "gray")),
                rx.badge(f"XP {agent['xp']}", variant="outline"),
                rx.badge(agent["status"], color_scheme="green" if agent["status"] == "idle" else "yellow"),
                spacing="2",
                wrap="wrap",
            ),
            rx.text(agent["goal"], size="2", color_scheme="gray"),
            rx.text(f"Skills: {agent['skills']}", size="1", color_scheme="gray"),
            direction="column",
            spacing="3",
        ),
        cursor="pointer",
        on_click=ChatState.select_agent(agent["name"]),
        _hover={"border_color": "var(--accent-9)"},
        width="100%",
    )

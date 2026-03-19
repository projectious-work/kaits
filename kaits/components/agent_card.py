"""Agent card component — RPG-style agent profile with level-gated visuals."""

import reflex as rx

from kaits.state.chat import ChatState


def _level_border(level: rx.Var[str], width: str = "1px") -> rx.Var[str]:
    """Return a full CSS border string for a given level."""
    return rx.match(
        level,
        ("junior", f"{width} solid var(--green-7)"),
        ("mid", f"{width} solid var(--blue-7)"),
        ("senior", f"{width} solid var(--purple-7)"),
        ("principal", f"{width} solid var(--orange-7)"),
        f"{width} solid var(--gray-7)",
    )


def _stat_pill(label: str, value: rx.Var[str] | rx.Component) -> rx.Component:
    """A compact stat display: label + value."""
    return rx.flex(
        rx.text(label, size="1", color_scheme="gray"),
        rx.text(value, size="1", weight="medium") if isinstance(value, rx.Var) else value,
        direction="column",
        align="center",
        padding_x="8px",
        padding_y="4px",
        bg="var(--gray-3)",
        border_radius="6px",
        flex="1",
    )


def agent_card(agent: dict[str, str]) -> rx.Component:
    """A card showing an agent's profile with RPG-style level visuals."""
    return rx.card(
        rx.flex(
            # Avatar with XP ring + name + role
            rx.flex(
                rx.box(
                    rx.avatar(fallback=agent["initials"], size="4"),
                    # XP ring: colored border around avatar when XP > 0
                    style={
                        "border": rx.cond(
                            agent["xp_progress"].to(int) > 0,
                            _level_border(agent["level"], "3px"),
                            "3px solid var(--gray-5)",
                        ),
                        "border_radius": "50%",
                        "padding": "2px",
                    },
                ),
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
                rx.cond(
                    agent["department"] != "",
                    rx.badge(agent["department"], variant="surface", color_scheme="gray"),
                ),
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
            # Character sheet stats row
            rx.flex(
                _stat_pill("Tools", rx.text(agent["tool_count"], " / ", agent["max_tools"], size="1", weight="medium")),
                _stat_pill("Model", agent["model"]),
                spacing="2",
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
        style={
            "border": _level_border(agent["level"]),
            "&:hover": {"border_color": "var(--accent-9)", "box_shadow": "0 0 8px var(--accent-5)"},
        },
        width="100%",
    )

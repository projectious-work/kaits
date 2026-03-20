"""Agent card component — RPG-style agent profile with level-gated visuals."""

import reflex as rx

from kaits.state.chat import ChatState

# ---------------------------------------------------------------------------
# Radar chart thumbnail (inline SVG — no grid, no labels, shape only)
# ---------------------------------------------------------------------------

# Grid ring radii for the 60px thumbnail background (radius=26, levels at 0.5 and 1.0)
_THUMB_GRID_R50 = 13.0   # 0.5 * 26
_THUMB_GRID_R100 = 26.0  # 1.0 * 26


def _radar_thumbnail(agent: dict[str, str]) -> rx.Component:
    """60x60 px radar chart thumbnail using pre-computed polygon points.

    The polygon points string is computed server-side in ``_agent_ui_dict``
    so this component is purely declarative -- no math in the template.
    """
    def _grid_ring(r: float) -> rx.Component:
        # Approximate regular pentagon at given radius via SVG polygon
        # We use a simple circle-ish placeholder since exact pentagon
        # points vary per radius — but for thumbnail visual accuracy we
        # compute them directly here.
        import math

        n = 5
        pts_parts = []
        for i in range(n):
            angle = -math.pi / 2 + (2 * math.pi / n) * i
            x = 30.0 + r * math.cos(angle)
            y = 30.0 + r * math.sin(angle)
            pts_parts.append(f"{x:.2f},{y:.2f}")
        pts = " ".join(pts_parts)
        return rx.el.polygon(
            points=pts,
            fill="none",
            stroke="var(--gray-5)",
            stroke_width="0.75",
        )

    return rx.el.svg(
        # Background grid rings at 50% and 100%
        _grid_ring(_THUMB_GRID_R50),
        _grid_ring(_THUMB_GRID_R100),
        # Capability polygon (points pre-computed server-side)
        rx.el.polygon(
            points=agent["radar_points"],
            fill="var(--blue-9)",
            fill_opacity="0.35",
            stroke="var(--blue-9)",
            stroke_width="1.5",
            stroke_opacity="0.9",
            stroke_linejoin="round",
        ),
        view_box="0 0 60 60",
        width="60px",
        height="60px",
    )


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
            # Character sheet stats row with radar thumbnail
            rx.flex(
                _stat_pill("Tools", rx.text(agent["tool_count"], " / ", agent["max_tools"], size="1", weight="medium")),
                _stat_pill("Model", agent["model"]),
                rx.box(
                    _radar_thumbnail(agent),
                    title="Capability profile: Quality / Speed / Reliability / Breadth / Efficiency",
                    style={"cursor": "default"},
                ),
                spacing="2",
                width="100%",
                align="center",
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

"""Skill tree component — role-based skill visualization with lock/unlock states (BACK-026)."""

import reflex as rx

from kaits.state.skill_tree import SkillTreeState


def _status_color(status: rx.Var[str]) -> rx.Var[str]:
    """Map skill status to a Radix color scheme."""
    return rx.match(
        status,
        ("acquired", "green"),
        ("available", "blue"),
        ("locked", "gray"),
        "gray",
    )


def _status_border(status: rx.Var[str]) -> rx.Var[str]:
    """Map skill status to a CSS border string."""
    return rx.match(
        status,
        ("acquired", "1px solid var(--green-7)"),
        ("available", "1px solid var(--blue-7)"),
        ("locked", "1px solid var(--gray-5)"),
        "1px solid var(--gray-5)",
    )


def _status_icon(status: rx.Var[str]) -> rx.Component:
    """Render the status indicator icon for a skill node."""
    return rx.match(
        status,
        ("acquired", rx.icon("check-circle", size=14, color="var(--green-9)")),
        ("available", rx.icon("unlock", size=14, color="var(--blue-9)")),
        rx.icon("lock", size=14, color="var(--gray-8)"),
    )


def _level_color(level: rx.Var[str]) -> rx.Var[str]:
    """Map required_level to a Radix color scheme for the badge."""
    return rx.match(
        level,
        ("junior", "green"),
        ("mid", "blue"),
        ("senior", "purple"),
        ("principal", "orange"),
        "gray",
    )


def _skill_node_card(node: dict[str, str]) -> rx.Component:
    """Render a single skill node card."""
    return rx.card(
        rx.flex(
            # Icon + name row
            rx.flex(
                rx.cond(
                    node["icon"] != "",
                    rx.icon(node["icon"], size=18, color="var(--gray-11)"),
                ),
                rx.text(node["name"], size="2", weight="medium"),
                rx.spacer(),
                _status_icon(node["status"]),
                spacing="2",
                align="center",
                width="100%",
            ),
            # Description
            rx.text(node["description"], size="1", color_scheme="gray"),
            # Badges row: required level + category
            rx.flex(
                rx.badge(
                    node["required_level"],
                    color_scheme=_level_color(node["required_level"]),
                    variant="soft",
                    size="1",
                ),
                rx.badge(node["category"], variant="outline", size="1", color_scheme="gray"),
                spacing="1",
                wrap="wrap",
            ),
            # Prerequisites (shown only when non-empty)
            rx.cond(
                node["prerequisites"] != "",
                rx.text(
                    rx.text.em("Requires: "),
                    node["prerequisites"],
                    size="1",
                    color_scheme="gray",
                ),
            ),
            direction="column",
            spacing="2",
        ),
        style={
            "border": _status_border(node["status"]),
            "opacity": rx.cond(node["status"] == "locked", "0.55", "1.0"),
        },
        width="100%",
    )


def _category_section(category_label: str, nodes: list[dict[str, str]]) -> rx.Component:
    """A labeled section of skill nodes for a single category."""
    return rx.flex(
        rx.flex(
            rx.text(category_label, size="3", weight="bold", color_scheme="gray"),
            rx.separator(orientation="horizontal", flex="1"),
            spacing="2",
            align="center",
            width="100%",
        ),
        rx.grid(
            rx.foreach(nodes, _skill_node_card),
            columns="2",
            spacing="3",
            width="100%",
        ),
        direction="column",
        spacing="3",
        width="100%",
    )


def _skill_grid() -> rx.Component:
    """Render all skill nodes grouped by category."""
    # Split nodes by category using rx.foreach for reactive rendering.
    # Since Reflex doesn't support reactive group_by, we filter three times.
    core_nodes = SkillTreeState.skill_nodes.filter(lambda n: n["category"] == "core")  # type: ignore[attr-defined]
    advanced_nodes = SkillTreeState.skill_nodes.filter(lambda n: n["category"] == "advanced")  # type: ignore[attr-defined]
    spec_nodes = SkillTreeState.skill_nodes.filter(lambda n: n["category"] == "specialization")  # type: ignore[attr-defined]
    return rx.flex(
        rx.cond(
            core_nodes.length() > 0,
            _category_section("Core", core_nodes),
        ),
        rx.cond(
            advanced_nodes.length() > 0,
            _category_section("Advanced", advanced_nodes),
        ),
        rx.cond(
            spec_nodes.length() > 0,
            _category_section("Specialization", spec_nodes),
        ),
        direction="column",
        spacing="6",
        width="100%",
    )


def _legend() -> rx.Component:
    """Status legend for the skill tree page."""
    return rx.flex(
        rx.flex(
            rx.icon("check-circle", size=12, color="var(--green-9)"),
            rx.text("Acquired", size="1", color_scheme="gray"),
            spacing="1",
            align="center",
        ),
        rx.flex(
            rx.icon("unlock", size=12, color="var(--blue-9)"),
            rx.text("Available", size="1", color_scheme="gray"),
            spacing="1",
            align="center",
        ),
        rx.flex(
            rx.icon("lock", size=12, color="var(--gray-8)"),
            rx.text("Locked", size="1", color_scheme="gray"),
            spacing="1",
            align="center",
        ),
        spacing="4",
        align="center",
        padding_x="4px",
    )


def skill_tree_page_content() -> rx.Component:
    """Full skill tree page content — agent selector + categorised skill grid."""
    return rx.flex(
        # Header
        rx.flex(
            rx.heading("Skill Tree", size="5"),
            rx.spacer(),
            _legend(),
            align="center",
            padding="16px",
            border_bottom="1px solid var(--gray-5)",
            width="100%",
        ),
        # Agent selector
        rx.box(
            rx.flex(
                rx.text("Agent", size="2", weight="medium", color_scheme="gray"),
                rx.select(
                    SkillTreeState.agent_name_options,
                    value=SkillTreeState.selected_agent_name,
                    placeholder="Select an agent…",
                    on_change=SkillTreeState.set_selected_agent_name,
                    size="3",
                    width="260px",
                ),
                spacing="3",
                align="center",
            ),
            padding="16px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Main content area
        rx.scroll_area(
            rx.box(
                rx.cond(
                    SkillTreeState.has_agent_selected,
                    rx.cond(
                        SkillTreeState.skill_nodes.length() > 0,
                        _skill_grid(),
                        rx.flex(
                            rx.text("No skills defined for this agent's role.", size="3", color_scheme="gray"),
                            align="center",
                            justify="center",
                            padding="48px",
                        ),
                    ),
                    rx.flex(
                        rx.icon("git-branch", size=40, color="var(--gray-7)"),
                        rx.text("Select an agent to view their skill tree.", size="3", color_scheme="gray"),
                        direction="column",
                        align="center",
                        justify="center",
                        spacing="3",
                        padding="64px",
                    ),
                ),
                padding="24px",
                width="100%",
            ),
            flex="1",
            width="100%",
        ),
        direction="column",
        height="100%",
        width="100%",
    )

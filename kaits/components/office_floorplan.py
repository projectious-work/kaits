"""Virtual office floor plan — SVG top-down view with agent dots in rooms (BACK-060)."""

import reflex as rx

from kaits.state.dashboard import DashboardState


def _room_rect(room: dict) -> rx.Component:
    """SVG rectangle for a single room."""
    return rx.el.g(
        rx.el.rect(
            x=room["x"],
            y=room["y"],
            width=room["w"],
            height=room["h"],
            fill="#24283b",
            stroke="#495057",
            stroke_width="2",
            rx="4",
        ),
        rx.el.text(
            room["label"],
            x=rx.Var.create(f"calc({room['x']} + 10)"),
            y=rx.Var.create(f"calc({room['y']} + 18)"),
            fill="#565f89",
            font_size="11",
            font_family="sans-serif",
        ),
    )


def _agent_dot(agent: dict) -> rx.Component:
    """SVG circle + initials for one agent in a room."""
    return rx.el.g(
        # Outer glow ring for active agents
        rx.el.circle(
            cx=agent["x"],
            cy=agent["y"],
            r="14",
            fill="transparent",
            stroke=agent["color"],
            stroke_width="1",
            opacity="0.3",
        ),
        # Main dot
        rx.el.circle(
            cx=agent["x"],
            cy=agent["y"],
            r="10",
            fill=agent["color"],
            stroke="#1a1b26",
            stroke_width="1.5",
        ),
        # Initials
        rx.el.text(
            agent["initials"],
            x=agent["x"],
            y=agent["y"],
            fill="white",
            font_size="8",
            font_family="sans-serif",
            text_anchor="middle",
            dominant_baseline="central",
            font_weight="bold",
        ),
        # Name tooltip label below dot
        rx.el.text(
            agent["name"],
            x=agent["x"],
            y=rx.Var.create(f"calc({agent['y']} + 20)"),
            fill="#565f89",
            font_size="8",
            font_family="sans-serif",
            text_anchor="middle",
        ),
    )


def office_floorplan_view() -> rx.Component:
    """SVG floor plan with named rooms and agent dots."""
    return rx.el.svg(
        # Background
        rx.el.rect(
            x="0",
            y="0",
            width="720",
            height="500",
            fill="#1a1b26",
            rx="6",
        ),
        # Rooms
        rx.foreach(DashboardState.floor_rooms, _room_rect),
        # Agent dots
        rx.foreach(DashboardState.agent_floor_positions, _agent_dot),
        # Legend at bottom
        rx.el.text("●", x="60", y="490", fill="#2f9e44", font_size="12"),
        rx.el.text("Executing", x="75", y="494", fill="#565f89", font_size="9", font_family="sans-serif"),
        rx.el.text("●", x="140", y="490", fill="#1971c2", font_size="12"),
        rx.el.text("Active", x="155", y="494", fill="#565f89", font_size="9", font_family="sans-serif"),
        rx.el.text("●", x="210", y="490", fill="#6741d9", font_size="12"),
        rx.el.text("Review", x="225", y="494", fill="#565f89", font_size="9", font_family="sans-serif"),
        rx.el.text("●", x="285", y="490", fill="#495057", font_size="12"),
        rx.el.text("Idle", x="300", y="494", fill="#565f89", font_size="9", font_family="sans-serif"),
        rx.el.text("●", x="340", y="490", fill="#e03131", font_size="12"),
        rx.el.text("Error", x="355", y="494", fill="#565f89", font_size="9", font_family="sans-serif"),
        view_box="0 0 720 500",
        width="100%",
        style={"maxHeight": "500px"},
    )

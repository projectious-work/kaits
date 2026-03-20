"""kaits-pixi — Reflex app with PixiJS office viewport experiment.

Demonstrates the hybrid pattern: PixiJS WebGL canvas for the game-like
office viewport, Reflex Python components for overlay panels.
"""

import reflex as rx

from kaits_pixi.components.office_viewport import office_viewport

# ---------------------------------------------------------------------------
# State (mock data, no backend)
# ---------------------------------------------------------------------------


class AppState(rx.State):
    """Mock state for the prototype."""

    view_mode: str = "office"
    selected_nav: int = 0

    @rx.var
    def agents(self) -> list[dict[str, str]]:
        return [
            {
                "name": "developer",
                "initials": "DE",
                "status": "executing",
                "color": "0x2f9e44",
                "cx": "160",
                "cy": "140",
                "task": "BACK-060",
            },
            {
                "name": "pm-agent",
                "initials": "PM",
                "status": "planning",
                "color": "0x4080c0",
                "cx": "670",
                "cy": "140",
                "task": "briefings",
            },
            {
                "name": "watchdog",
                "initials": "WD",
                "status": "reviewing",
                "color": "0xd08030",
                "cx": "450",
                "cy": "140",
                "task": "/release",
            },
            {
                "name": "researcher",
                "initials": "RE",
                "status": "idle",
                "color": "0x8060c0",
                "cx": "490",
                "cy": "315",
                "task": "",
            },
            {
                "name": "assistant",
                "initials": "AS",
                "status": "idle",
                "color": "0x607080",
                "cx": "200",
                "cy": "470",
                "task": "",
            },
        ]

    @rx.var
    def rooms(self) -> list[dict[str, str]]:
        return [
            {"id": "dev", "label": "DEV OFFICE", "x": "60", "y": "50", "w": "280", "h": "180"},
            {"id": "qa", "label": "QA LAB", "x": "360", "y": "50", "w": "200", "h": "180"},
            {"id": "pm", "label": "PM WAR ROOM", "x": "580", "y": "50", "w": "200", "h": "180"},
            {"id": "meeting", "label": "MEETING ROOM", "x": "60", "y": "250", "w": "320", "h": "140"},
            {"id": "library", "label": "RESEARCH LIBRARY", "x": "400", "y": "250", "w": "200", "h": "140"},
            {"id": "server", "label": "SERVER ROOM", "x": "620", "y": "250", "w": "160", "h": "140"},
            {"id": "break", "label": "BREAK ROOM", "x": "60", "y": "410", "w": "320", "h": "120"},
            {"id": "manager", "label": "MANAGER'S OFFICE", "x": "400", "y": "410", "w": "200", "h": "120"},
        ]

    @rx.var
    def agent_status_list(self) -> list[dict[str, str]]:
        return [
            {"name": "developer", "status": "executing", "task": "BACK-060"},
            {"name": "dev-junior", "status": "executing", "task": "BACK-063"},
            {"name": "pm-agent", "status": "planning", "task": "briefings"},
            {"name": "watchdog", "status": "reviewing", "task": "/release"},
            {"name": "researcher", "status": "researching", "task": "BACK-068"},
            {"name": "qa-lead", "status": "idle", "task": ""},
            {"name": "assistant", "status": "idle", "task": ""},
        ]

    @rx.var
    def events_list(self) -> list[dict[str, str]]:
        return [
            {"time": "22:15", "agent": "Developer", "summary": "completed BACK-068 research", "color": "green"},
            {"time": "22:13", "agent": "Watchdog", "summary": "fired /release trigger", "color": "orange"},
            {"time": "22:10", "agent": "PM", "summary": "created 3 task briefings", "color": "blue"},
            {"time": "22:08", "agent": "Developer", "summary": "handed off BACK-065", "color": "purple"},
            {"time": "22:05", "agent": "Heartbeat", "summary": "tick #47 — all agents OK", "color": "gray"},
        ]

    def set_nav(self, idx: int) -> None:
        self.selected_nav = idx


# ---------------------------------------------------------------------------
# Overlay components (pure Reflex/Python — no JavaScript)
# ---------------------------------------------------------------------------


def _kpi_card(label: str, value: str, color: str) -> rx.Component:
    return rx.card(
        rx.flex(
            rx.text(label, size="1", color="var(--gray-10)", weight="medium"),
            rx.text(value, size="5", weight="bold", color=f"var(--{color}-11)"),
            direction="column",
            align="center",
            spacing="0",
            padding="4px 12px",
        ),
        size="1",
        style={
            "minWidth": "70px",
            "textAlign": "center",
            "background": "rgba(15, 22, 38, 0.7)",
            "border": "1px solid rgba(80, 120, 160, 0.25)",
            "&:hover": {"borderColor": "var(--amber-7)", "boxShadow": "0 0 12px rgba(200, 168, 80, 0.1)"},
            "transition": "all 0.2s",
        },
    )


def _feed_row(event: dict) -> rx.Component:
    return rx.flex(
        rx.box(
            width="2px",
            min_height="20px",
            border_radius="1px",
            bg=rx.match(
                event["color"],
                ("green", "var(--green-9)"),
                ("orange", "var(--orange-9)"),
                ("blue", "var(--blue-9)"),
                ("purple", "var(--purple-9)"),
                "var(--gray-8)",
            ),
        ),
        rx.flex(
            rx.flex(
                rx.text(event["time"], size="1", color="var(--gray-10)", style={"fontFamily": "monospace"}),
                rx.text(event["agent"], size="1", weight="bold"),
                spacing="1",
            ),
            rx.text(event["summary"], size="1", color="var(--gray-10)"),
            direction="column",
            spacing="0",
        ),
        spacing="2",
        padding_y="2px",
    )


def _nav_item(label: str, icon: str, active: bool = False) -> rx.Component:
    return rx.flex(
        rx.text(icon, size="2"),
        rx.text(
            label,
            size="1",
            weight="bold" if active else "regular",
            color="var(--amber-9)" if active else "var(--gray-11)",
        ),
        spacing="2",
        align="center",
        padding="5px 10px",
        border_radius="3px",
        bg="rgba(200, 168, 80, 0.1)" if active else "transparent",
        border="1px solid rgba(200, 170, 80, 0.3)" if active else "1px solid transparent",
        style={
            "cursor": "pointer",
            "&:hover": {"background": "rgba(64, 128, 192, 0.08)", "borderColor": "rgba(80,120,160,0.25)"},
            "transition": "all 0.15s",
        },
    )


def _agent_status_row(agent: dict) -> rx.Component:
    return rx.flex(
        rx.box(
            width="7px",
            height="7px",
            border_radius="50%",
            flex_shrink="0",
            bg=rx.match(
                agent["status"],
                ("executing", "#2f9e44"),
                ("planning", "#4080c0"),
                ("reviewing", "#d08030"),
                ("researching", "#8060c0"),
                "#607080",
            ),
            style={
                "boxShadow": rx.match(
                    agent["status"],
                    ("executing", "0 0 6px #2f9e44"),
                    ("planning", "0 0 6px #4080c0"),
                    ("reviewing", "0 0 6px #d08030"),
                    ("researching", "0 0 6px #8060c0"),
                    "none",
                )
            },
        ),
        rx.flex(
            rx.text(agent["name"], size="1", weight="medium"),
            rx.text(agent["task"], size="1", color="var(--gray-10)", style={"fontFamily": "monospace"}),
            direction="column",
            spacing="0",
        ),
        spacing="2",
        align="center",
        padding_y="2px",
    )


def left_panel() -> rx.Component:
    return rx.flex(
        rx.text(
            "NAVIGATION",
            size="1",
            weight="bold",
            color="var(--gray-10)",
            style={"letterSpacing": "2px", "fontSize": "8px"},
        ),
        _nav_item("Dashboard", "◉", active=True),
        _nav_item("Chat", "💬"),
        _nav_item("Tasks", "☰"),
        _nav_item("Projects", "▦"),
        _nav_item("Settings", "⚙"),
        rx.separator(style={"background": "rgba(80,120,160,0.25)"}),
        rx.text(
            "AGENT STATUS",
            size="1",
            weight="bold",
            color="var(--gray-10)",
            style={"letterSpacing": "2px", "fontSize": "8px"},
        ),
        rx.foreach(AppState.agent_status_list, _agent_status_row),
        direction="column",
        spacing="1",
        padding="12px",
        width="170px",
        position="absolute",
        top="54px",
        left="0",
        bottom="32px",
        z_index="10",
        bg="rgba(10, 14, 23, 0.88)",
        style={"backdropFilter": "blur(16px)"},
        border_right="1px solid rgba(80, 120, 160, 0.25)",
        overflow_y="auto",
    )


def kpi_bar() -> rx.Component:
    return rx.flex(
        rx.text(
            "kaits",
            size="5",
            weight="bold",
            color="var(--amber-9)",
            style={"textShadow": "0 0 20px rgba(200, 168, 80, 0.3)"},
        ),
        rx.text("VIRTUAL COMPANY HQ", size="1", color="var(--gray-10)", style={"letterSpacing": "2px"}),
        rx.spacer(),
        rx.flex(
            _kpi_card("Agents", "5", "blue"),
            _kpi_card("Active", "3", "blue"),
            _kpi_card("Done", "12", "green"),
            _kpi_card("Review", "1", "orange"),
            _kpi_card("Health", "OK", "green"),
            _kpi_card("Cost", "$0.42", "purple"),
            spacing="2",
        ),
        align="center",
        spacing="3",
        padding="8px 16px",
        height="54px",
        width="100%",
        position="absolute",
        top="0",
        left="0",
        right="0",
        z_index="10",
        bg="rgba(10, 14, 23, 0.88)",
        style={"backdropFilter": "blur(16px)"},
        border_bottom="1px solid rgba(200, 170, 80, 0.3)",
    )


def activity_panel() -> rx.Component:
    return rx.flex(
        rx.text("LIVE ACTIVITY", size="1", weight="bold", color="var(--gray-10)", style={"letterSpacing": "2px"}),
        rx.flex(
            rx.foreach(AppState.events_list, _feed_row),
            direction="column",
            spacing="1",
        ),
        rx.separator(),
        rx.text("TRIGGERS", size="1", weight="bold", color="var(--gray-10)", style={"letterSpacing": "2px"}),
        rx.flex(
            rx.text("/release", size="2", color="var(--orange-9)", style={"fontFamily": "monospace"}),
            rx.spacer(),
            rx.badge("3/5", color_scheme="blue", size="1"),
            align="center",
        ),
        rx.flex(
            rx.text("/quality-gate", size="2", color="var(--green-9)", style={"fontFamily": "monospace"}),
            rx.spacer(),
            rx.badge("PASS", color_scheme="green", size="1"),
            align="center",
        ),
        direction="column",
        spacing="2",
        padding="12px",
        width="200px",
        position="absolute",
        top="54px",
        right="0",
        bottom="32px",
        z_index="10",
        bg="rgba(10, 14, 23, 0.88)",
        style={"backdropFilter": "blur(16px)"},
        border_left="1px solid rgba(80, 120, 160, 0.25)",
        overflow_y="auto",
    )


def status_bar() -> rx.Component:
    return rx.flex(
        rx.text(
            "▶ 1x  |  Tick #47", size="1", color="var(--amber-9)", weight="bold", style={"fontFamily": "monospace"}
        ),
        rx.spacer(),
        rx.text("Queue: 3  |  Cost: $0.42", size="1", color="var(--gray-10)", style={"fontFamily": "monospace"}),
        rx.spacer(),
        rx.text("● All agents OK", size="1", color="var(--green-9)"),
        align="center",
        padding_x="16px",
        height="32px",
        position="absolute",
        bottom="0",
        left="0",
        right="0",
        z_index="10",
        bg="rgba(10, 14, 23, 0.9)",
        style={"backdropFilter": "blur(16px)"},
        border_top="1px solid rgba(200, 170, 80, 0.3)",
    )


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------


def index() -> rx.Component:
    return rx.box(
        # PixiJS viewport (full screen, z-index 0)
        rx.box(
            office_viewport(),
            position="absolute",
            inset="0",
            z_index="0",
        ),
        # Overlay panels (z-index 10)
        kpi_bar(),
        left_panel(),
        activity_panel(),
        status_bar(),
        width="100vw",
        height="100vh",
        position="relative",
        overflow="hidden",
        bg="#0a0e17",
    )


app = rx.App(
    theme=rx.theme(appearance="dark", accent_color="amber"),
)
app.add_page(index, route="/", title="kaits — Virtual Company HQ")

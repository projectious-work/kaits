"""kaits — main app entry point (BACK-060: dashboard-first redesign)."""

import reflex as rx

from kaits.api import create_api_app
from kaits.components.activity_feed import activity_feed_panel
from kaits.components.agent_card import agent_card
from kaits.components.budget_panel import budget_panel
from kaits.components.chat import chat_panel
from kaits.components.creator import character_creator_dialog
from kaits.components.heartbeat_panel import heartbeat_panel
from kaits.components.kpi_cards import kpi_row
from kaits.components.notifications import attention_badge
from kaits.components.office_floorplan import office_floorplan_view
from kaits.components.project_list import project_overview
from kaits.components.settings_page import settings_page_content
from kaits.components.skill_tree import skill_tree_page_content
from kaits.components.status_bar import status_bar
from kaits.components.sync_panel import sync_panel
from kaits.components.task_flow import task_flow_view
from kaits.components.task_list import task_overview
from kaits.components.voice_panel import voice_button, voice_panel  # noqa: F401
from kaits.config import setup_logging
from kaits.pwa import notification_script, pwa_head_meta
from kaits.state.budget import BudgetState
from kaits.state.chat import ChatState
from kaits.state.creator import CreatorState
from kaits.state.dashboard import DashboardState
from kaits.state.notifications import NotificationState
from kaits.state.projects import ProjectState
from kaits.state.settings import SettingsState
from kaits.state.skill_tree import SkillTreeState
from kaits.state.sync import SyncState
from kaits.state.tasks import TaskState
from kaits.state.voice import VoiceState  # noqa: F401
from kaits.voice.fallback import web_speech_recognition_script, web_speech_synthesis_script

setup_logging()


# ---------------------------------------------------------------------------
# Shared layout helpers
# ---------------------------------------------------------------------------


def _party_status_bar() -> rx.Component:
    """Team-wide summary bar at the top of the sidebar."""
    ps = ChatState.party_summary
    return rx.flex(
        rx.flex(
            rx.icon("users", size=14, color="var(--gray-11)"),
            rx.text(ps["count"], size="1", weight="bold"),
            spacing="1",
            align="center",
        ),
        rx.flex(
            rx.icon("zap", size=14, color="var(--orange-9)"),
            rx.text(ps["total_xp"], " XP", size="1"),
            spacing="1",
            align="center",
        ),
        rx.flex(
            rx.icon("trophy", size=14, color="var(--purple-9)"),
            rx.text(ps["top_level"], size="1"),
            spacing="1",
            align="center",
        ),
        spacing="4",
        padding_x="16px",
        padding_y="8px",
        bg="var(--gray-3)",
        border_bottom="1px solid var(--gray-5)",
        justify="center",
    )


def _nav_link(label: str, icon_name: str, href: str, current: str, badge: rx.Component | None = None) -> rx.Component:
    """A single navigation link, highlighted if it matches current route."""
    is_active = label.lower() == current.lower()
    children = [
        rx.icon(icon_name, size=14),
        rx.text(label, size="1", weight="bold" if is_active else "regular"),
    ]
    if badge is not None:
        children.append(badge)
    return rx.link(
        rx.flex(
            *children,
            spacing="1",
            align="center",
            padding="4px 8px",
            border_radius="var(--radius-2)",
            bg="var(--accent-3)" if is_active else "transparent",
        ),
        href=href,
        underline="none",
    )


def nav_sidebar(current: str = "dashboard") -> rx.Component:
    """Left sidebar with nav links, party stats, and agent cards."""
    return rx.flex(
        # Header with collapse toggle
        rx.flex(
            rx.heading("kaits", size="5"),
            rx.spacer(),
            rx.icon_button(
                rx.icon(
                    rx.cond(ChatState.sidebar_collapsed, "panel-left-open", "panel-left-close"),
                    size=16,
                ),
                variant="ghost",
                size="1",
                on_click=ChatState.toggle_sidebar,
                aria_label="Toggle sidebar",
            ),
            align="center",
            padding="16px",
        ),
        # Navigation
        rx.flex(
            _nav_link("Dashboard", "layout-dashboard", "/", current),
            _nav_link("Chat", "message-square", "/chat", current),
            _nav_link("Tasks", "list-checks", "/tasks", current, badge=attention_badge()),
            _nav_link("Skills", "git-branch", "/skills", current),
            _nav_link("Projects", "folder-kanban", "/projects", current),
            _nav_link("Settings", "settings", "/settings", current),
            spacing="1",
            direction="column",
            padding_x="12px",
            padding_y="8px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Party status bar
        _party_status_bar(),
        # Agent cards
        rx.flex(
            rx.foreach(ChatState.agents_list, agent_card),
            direction="column",
            spacing="3",
            padding="16px",
            overflow_y="auto",
            flex="1",
        ),
        # New Agent button
        rx.box(
            rx.button(
                rx.icon("plus", size=16),
                "New Agent",
                variant="soft",
                width="100%",
                size="3",
                on_click=CreatorState.open_creator,
            ),
            padding="16px",
            width="100%",
        ),
        direction="column",
        width=rx.cond(ChatState.sidebar_collapsed, "0px", "280px"),
        min_width=rx.cond(ChatState.sidebar_collapsed, "0px", "280px"),
        height="100vh",
        border_right=rx.cond(ChatState.sidebar_collapsed, "none", "1px solid var(--gray-5)"),
        bg="var(--gray-2)",
        overflow="hidden",
        transition="width 0.2s, min-width 0.2s",
    )


def _expand_sidebar_button() -> rx.Component:
    """Floating button to re-open collapsed sidebar."""
    return rx.cond(
        ChatState.sidebar_collapsed,
        rx.box(
            rx.icon_button(
                rx.icon("panel-left-open", size=16),
                variant="ghost",
                size="2",
                on_click=ChatState.toggle_sidebar,
                aria_label="Open sidebar",
            ),
            position="absolute",
            top="16px",
            left="8px",
            z_index="10",
        ),
    )


# ---------------------------------------------------------------------------
# Dashboard page (new index — BACK-060)
# ---------------------------------------------------------------------------


def dashboard_page() -> rx.Component:
    """Main dashboard — KPIs, task flow / office view, activity feed."""
    return rx.flex(
        nav_sidebar("dashboard"),
        rx.flex(
            _expand_sidebar_button(),
            # Header with KPIs
            rx.box(
                kpi_row(),
                padding="12px 16px",
                border_bottom="1px solid var(--gray-5)",
                width="100%",
            ),
            # Main content area (3-column: main + right sidebar)
            rx.flex(
                # Center — view toggle + main view + activity feed
                rx.flex(
                    # View toggle
                    rx.flex(
                        rx.button(
                            "Task Flow",
                            variant=rx.cond(DashboardState.view_mode == "task_flow", "solid", "outline"),
                            size="1",
                            on_click=DashboardState.set_view_mode("task_flow"),
                        ),
                        rx.button(
                            "Office View",
                            variant=rx.cond(DashboardState.view_mode == "office_view", "solid", "outline"),
                            size="1",
                            on_click=DashboardState.set_view_mode("office_view"),
                        ),
                        spacing="2",
                        padding="8px 16px",
                    ),
                    # Main view (toggleable)
                    rx.box(
                        rx.cond(
                            DashboardState.view_mode == "task_flow",
                            task_flow_view(),
                            office_floorplan_view(),
                        ),
                        padding="0 16px",
                        flex="1",
                        overflow="auto",
                    ),
                    # Activity feed
                    rx.box(
                        activity_feed_panel(),
                        padding="8px 16px",
                        max_height="280px",
                    ),
                    direction="column",
                    flex="1",
                    overflow="hidden",
                ),
                # Right sidebar — heartbeat + triggers + budget
                rx.flex(
                    heartbeat_panel(),
                    budget_panel(),
                    direction="column",
                    spacing="2",
                    width="220px",
                    min_width="220px",
                    padding="12px 8px",
                    border_left="1px solid var(--gray-5)",
                    overflow_y="auto",
                ),
                flex="1",
                overflow="hidden",
            ),
            # Bottom status bar
            status_bar(),
            direction="column",
            flex="1",
            height="100vh",
            position="relative",
        ),
        character_creator_dialog(),
        direction="row",
        width="100%",
        height="100vh",
    )


# ---------------------------------------------------------------------------
# Chat page (moved from /)
# ---------------------------------------------------------------------------


def chat_page() -> rx.Component:
    """Chat interface — agent conversation with voice controls."""
    return rx.flex(
        nav_sidebar("chat"),
        rx.box(
            _expand_sidebar_button(),
            # Voice scripts (BACK-071)
            web_speech_recognition_script(),
            web_speech_synthesis_script(),
            # Voice status panel (shown when voice active)
            voice_panel(),
            chat_panel(),
            flex="1",
            height="100vh",
            position="relative",
        ),
        character_creator_dialog(),
        direction="row",
        width="100%",
        height="100vh",
    )


# ---------------------------------------------------------------------------
# Existing pages (updated sidebar)
# ---------------------------------------------------------------------------


def tasks_page() -> rx.Component:
    """Tasks page — sidebar + task overview."""
    return rx.flex(
        nav_sidebar("tasks"),
        rx.box(
            _expand_sidebar_button(),
            rx.flex(
                task_overview(),
                rx.box(
                    sync_panel(),
                    padding="16px",
                    border_top="1px solid var(--gray-5)",
                    width="100%",
                ),
                direction="column",
                flex="1",
                height="100vh",
                overflow_y="auto",
            ),
            flex="1",
            height="100vh",
            position="relative",
        ),
        direction="row",
        width="100%",
        height="100vh",
    )


def skills_page() -> rx.Component:
    """Skills page — sidebar + skill tree visualization (BACK-026)."""
    return rx.flex(
        nav_sidebar("skills"),
        rx.box(
            _expand_sidebar_button(),
            skill_tree_page_content(),
            flex="1",
            height="100vh",
            position="relative",
        ),
        direction="row",
        width="100%",
        height="100vh",
    )


def projects_page() -> rx.Component:
    """Projects page — sidebar + project overview (BACK-052)."""
    return rx.flex(
        nav_sidebar("projects"),
        rx.box(
            _expand_sidebar_button(),
            project_overview(),
            flex="1",
            height="100vh",
            position="relative",
        ),
        direction="row",
        width="100%",
        height="100vh",
    )


# ---------------------------------------------------------------------------
# App and routing
# ---------------------------------------------------------------------------

app = rx.App(
    theme=rx.theme(appearance="dark", accent_color="blue"),
    style={
        "@keyframes pulse": {
            "0%, 100%": {"opacity": "1", "transform": "scale(1)"},
            "50%": {"opacity": "0.7", "transform": "scale(1.05)"},
        },
        "@keyframes subtle-pulse": {
            "0%, 100%": {"opacity": "1"},
            "50%": {"opacity": "0.6"},
        },
    },
    head_components=[pwa_head_meta(), notification_script()],
)

app.add_page(
    dashboard_page,
    route="/",
    title="kaits — Dashboard",
    on_load=[ChatState.on_load, DashboardState.on_load, BudgetState.on_load, NotificationState.refresh],
)
app.add_page(
    chat_page,
    route="/chat",
    title="kaits — Chat",
    on_load=ChatState.on_load,
)
app.add_page(
    tasks_page,
    route="/tasks",
    title="kaits — Tasks",
    on_load=[ChatState.on_load, TaskState.on_load, SyncState.on_load, NotificationState.refresh],
)
app.add_page(
    skills_page,
    route="/skills",
    title="kaits — Skill Tree",
    on_load=[ChatState.on_load, SkillTreeState.on_load],
)
app.add_page(
    projects_page,
    route="/projects",
    title="kaits — Projects",
    on_load=[ChatState.on_load, ProjectState.on_load],
)


def settings_page() -> rx.Component:
    """Settings page — configuration cards (BACK-066)."""
    return rx.flex(
        nav_sidebar("settings"),
        rx.box(
            _expand_sidebar_button(),
            settings_page_content(),
            flex="1",
            height="100vh",
            position="relative",
        ),
        direction="row",
        width="100%",
        height="100vh",
    )


app.add_page(
    settings_page,
    route="/settings",
    title="kaits — Settings",
    on_load=[ChatState.on_load, SettingsState.on_load],
)

# ---------------------------------------------------------------------------
# REST API mount (BACK-070)
# ---------------------------------------------------------------------------

api = create_api_app()
app.api = api  # type: ignore[attr-defined]

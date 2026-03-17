"""kaits — main app entry point."""

import reflex as rx

from kaits.components.agent_card import agent_card
from kaits.components.chat import chat_panel
from kaits.components.creator import character_creator_dialog
from kaits.components.notifications import attention_badge
from kaits.components.project_list import project_overview
from kaits.components.skill_tree import skill_tree_page_content
from kaits.components.sync_panel import sync_panel
from kaits.components.task_list import task_overview
from kaits.config import setup_logging
from kaits.state.chat import ChatState
from kaits.state.creator import CreatorState
from kaits.state.notifications import NotificationState
from kaits.state.projects import ProjectState
from kaits.state.skill_tree import SkillTreeState
from kaits.state.sync import SyncState
from kaits.state.tasks import TaskState

# Initialize structured logging early. Called after imports so all loggers
# created at module level (via getLogger(__name__)) pick up the config.
setup_logging()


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


def sidebar() -> rx.Component:
    """Left sidebar with party stats, agent cards, and new-agent button."""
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
            rx.link(
                rx.flex(rx.icon("message-square", size=14), rx.text("Chat", size="1"), spacing="1", align="center"),
                href="/",
                underline="none",
            ),
            rx.link(
                rx.flex(
                    rx.icon("list-checks", size=14),
                    rx.text("Tasks", size="1"),
                    attention_badge(),
                    spacing="1",
                    align="center",
                ),
                href="/tasks",
                underline="none",
            ),
            rx.link(
                rx.flex(
                    rx.icon("git-branch", size=14),
                    rx.text("Skills", size="1"),
                    spacing="1",
                    align="center",
                ),
                href="/skills",
                underline="none",
            ),
            rx.link(
                rx.flex(
                    rx.icon("folder-kanban", size=14),
                    rx.text("Projects", size="1"),
                    spacing="1",
                    align="center",
                ),
                href="/projects",
                underline="none",
            ),
            spacing="4",
            padding_x="16px",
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
        width=rx.cond(ChatState.sidebar_collapsed, "0px", "320px"),
        min_width=rx.cond(ChatState.sidebar_collapsed, "0px", "320px"),
        height="100vh",
        border_right=rx.cond(ChatState.sidebar_collapsed, "none", "1px solid var(--gray-5)"),
        bg="var(--gray-2)",
        overflow="hidden",
        transition="width 0.2s, min-width 0.2s",
    )


def index() -> rx.Component:
    """Main dashboard page — sidebar + chat panel + creator dialog."""
    return rx.flex(
        sidebar(),
        rx.box(
            # Show expand button when sidebar is collapsed
            rx.cond(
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
            ),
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


app = rx.App(
    theme=rx.theme(appearance="dark", accent_color="blue"),
    style={
        "@keyframes pulse": {
            "0%, 100%": {"opacity": "1", "transform": "scale(1)"},
            "50%": {"opacity": "0.7", "transform": "scale(1.05)"},
        },
    },
)


def tasks_page() -> rx.Component:
    """Tasks page — sidebar + task overview."""
    return rx.flex(
        sidebar(),
        rx.box(
            rx.cond(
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
            ),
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
        sidebar(),
        rx.box(
            rx.cond(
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
            ),
            skill_tree_page_content(),
            flex="1",
            height="100vh",
            position="relative",
        ),
        direction="row",
        width="100%",
        height="100vh",
    )


app.add_page(index, route="/", title="kaits — AI Agent Orchestrator", on_load=ChatState.on_load)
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


def projects_page() -> rx.Component:
    """Projects page — sidebar + project overview (BACK-052)."""
    return rx.flex(
        sidebar(),
        rx.box(
            rx.cond(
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
            ),
            project_overview(),
            flex="1",
            height="100vh",
            position="relative",
        ),
        direction="row",
        width="100%",
        height="100vh",
    )


app.add_page(
    projects_page,
    route="/projects",
    title="kaits — Projects",
    on_load=[ChatState.on_load, ProjectState.on_load],
)

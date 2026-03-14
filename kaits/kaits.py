"""kaits — main app entry point."""

import reflex as rx

from kaits.components.agent_card import agent_card
from kaits.components.chat import chat_panel
from kaits.components.creator import character_creator_dialog
from kaits.config import setup_logging
from kaits.state.chat import ChatState
from kaits.state.creator import CreatorState

# Initialize structured logging early. Called after imports so all loggers
# created at module level (via getLogger(__name__)) pick up the config.
setup_logging()


def sidebar() -> rx.Component:
    """Left sidebar with agent cards and new-agent button."""
    return rx.flex(
        rx.heading("kaits", size="5", padding="16px"),
        rx.text("Your AI Agent Team", size="2", color_scheme="gray", padding_x="16px"),
        rx.separator(),
        rx.flex(
            rx.foreach(ChatState.agents_list, agent_card),
            direction="column",
            spacing="3",
            padding="16px",
            overflow_y="auto",
            flex="1",
        ),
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
        width="320px",
        min_width="320px",
        height="100vh",
        border_right="1px solid var(--gray-5)",
        bg="var(--gray-2)",
    )


def index() -> rx.Component:
    """Main dashboard page — sidebar + chat panel + creator dialog."""
    return rx.flex(
        sidebar(),
        rx.box(
            chat_panel(),
            flex="1",
            height="100vh",
        ),
        character_creator_dialog(),
        direction="row",
        width="100%",
        height="100vh",
    )


app = rx.App(
    theme=rx.theme(appearance="dark", accent_color="blue"),
)
app.add_page(index, route="/", title="kaits — AI Agent Orchestrator", on_load=ChatState.on_load)

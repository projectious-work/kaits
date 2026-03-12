"""kaits — main app entry point."""

import reflex as rx

from kaits.components.agent_card import agent_card
from kaits.components.chat import chat_panel
from kaits.state.chat import ChatState


def sidebar() -> rx.Component:
    """Left sidebar with agent cards."""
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
        direction="column",
        width="320px",
        min_width="320px",
        height="100vh",
        border_right="1px solid var(--gray-5)",
        bg="var(--gray-2)",
    )


def index() -> rx.Component:
    """Main dashboard page — sidebar + chat panel."""
    return rx.flex(
        sidebar(),
        rx.box(
            chat_panel(),
            flex="1",
            height="100vh",
        ),
        direction="row",
        width="100%",
        height="100vh",
    )


app = rx.App(
    theme=rx.theme(appearance="dark", accent_color="blue"),
)
app.add_page(index, route="/", title="kaits — AI Agent Orchestrator", on_load=ChatState.on_load)

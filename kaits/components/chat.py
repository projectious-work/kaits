"""Chat interface component — message list and input."""

import reflex as rx

from kaits.state.chat import ChatState


def message_bubble(msg: dict[str, str]) -> rx.Component:
    """A single chat message bubble."""
    is_user = msg["role"] == "user"
    return rx.flex(
        rx.box(
            rx.markdown(msg["content"]),
            padding="12px 16px",
            border_radius="12px",
            max_width="80%",
            bg=rx.cond(is_user, "var(--accent-3)", "var(--gray-3)"),
        ),
        justify=rx.cond(is_user, "end", "start"),
        width="100%",
    )


def chat_messages() -> rx.Component:
    """Scrollable list of chat messages."""
    return rx.scroll_area(
        rx.flex(
            rx.foreach(ChatState.messages, message_bubble),
            direction="column",
            spacing="3",
            padding="16px",
            width="100%",
        ),
        flex="1",
        width="100%",
    )


def chat_input() -> rx.Component:
    """Message input with send button."""
    return rx.form(
        rx.flex(
            rx.input(
                name="message",
                placeholder="Type a message...",
                auto_complete="off",
                flex="1",
                size="3",
                disabled=ChatState.processing,
            ),
            rx.button(
                rx.cond(ChatState.processing, "...", "Send"),
                type="submit",
                size="3",
                disabled=ChatState.processing,
            ),
            spacing="2",
            width="100%",
            padding="16px",
        ),
        on_submit=ChatState.send_message,
        reset_on_submit=True,
        width="100%",
    )


def chat_panel() -> rx.Component:
    """Full chat panel — header, messages, and input."""
    return rx.flex(
        # Chat header
        rx.flex(
            rx.avatar(
                fallback=ChatState.current_agent_def["name"][0:2].upper(),
                size="3",
            ),
            rx.box(
                rx.heading(
                    ChatState.current_agent_def["name"].capitalize(),
                    size="3",
                ),
                rx.text(
                    ChatState.current_agent_def["role"],
                    size="2",
                    color_scheme="gray",
                ),
            ),
            spacing="3",
            align="center",
            padding="16px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Messages
        chat_messages(),
        # Input
        rx.box(
            chat_input(),
            border_top="1px solid var(--gray-5)",
        ),
        direction="column",
        height="100%",
        width="100%",
    )

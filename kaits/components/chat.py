"""Chat interface component — message list, input, and promotion toast."""

import reflex as rx

from kaits.state.chat import ChatState
from kaits.state.creator import CreatorState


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
    """Message input with send and mic buttons."""
    return rx.form(
        rx.flex(
            rx.input(
                name="message",
                placeholder="Type a message...",
                auto_complete=False,
                flex="1",
                size="3",
                disabled=ChatState.processing,
            ),
            rx.icon_button(
                rx.icon(rx.cond(ChatState.is_listening, "mic-off", "mic")),
                type="button",
                size="3",
                variant=rx.cond(ChatState.is_listening, "solid", "soft"),
                color_scheme=rx.cond(ChatState.is_listening, "red", "gray"),
                disabled=ChatState.processing,
                on_click=ChatState.start_listening,
                aria_label="Voice input",
            ),
            rx.button(
                rx.cond(ChatState.processing, "...", "Send"),
                type="submit",
                size="3",
                disabled=ChatState.processing,
                aria_label="Send message",
            ),
            spacing="2",
            width="100%",
            padding="16px",
        ),
        on_submit=ChatState.send_message,
        reset_on_submit=True,
        width="100%",
    )


def _personality_section(label: str, value: rx.Var[str]) -> rx.Component:
    """A single personality field displayed below the chat header."""
    return rx.cond(
        value != "",
        rx.text(
            rx.text.strong(label, size="1"),
            " ",
            value,
            size="1",
            color_scheme="gray",
            style={"max_height": "1.6em", "overflow": "hidden"},
        ),
    )


def _promotion_toast() -> rx.Component:
    """A dismissible banner shown when an agent levels up."""
    return rx.cond(
        ChatState.promotion_toast != "",
        rx.callout(
            rx.flex(
                rx.text(ChatState.promotion_toast, weight="bold"),
                rx.spacer(),
                rx.icon_button(
                    rx.icon("x", size=14),
                    variant="ghost",
                    size="1",
                    on_click=ChatState.dismiss_promotion,
                    aria_label="Dismiss promotion notification",
                ),
                align="center",
                width="100%",
            ),
            icon="trophy",
            color_scheme="green",
            width="100%",
        ),
    )


def chat_panel() -> rx.Component:
    """Full chat panel — header, messages, and input."""
    return rx.flex(
        # Mission-style chat header
        rx.flex(
            rx.flex(
                rx.avatar(
                    fallback=ChatState.current_agent_def["initials"],
                    size="3",
                ),
                rx.box(
                    rx.flex(
                        rx.heading(
                            ChatState.current_agent_def["name"],
                            size="3",
                        ),
                        rx.badge(
                            ChatState.current_agent_def["level"],
                            color_scheme=rx.match(
                                ChatState.current_agent_def["level"],
                                ("junior", "green"),
                                ("mid", "blue"),
                                ("senior", "purple"),
                                "orange",
                            ),
                            size="1",
                        ),
                        align="center",
                        spacing="2",
                    ),
                    rx.text(
                        ChatState.current_agent_def["role"],
                        " · ",
                        ChatState.current_agent_def["model"],
                        size="1",
                        color_scheme="gray",
                    ),
                ),
                spacing="3",
                align="center",
            ),
            rx.spacer(),
            rx.tooltip(
                rx.icon_button(
                    rx.icon("pencil"),
                    variant="ghost",
                    size="3",
                    on_click=CreatorState.open_editor(ChatState.current_agent),
                    aria_label="Edit agent",
                ),
                content="Edit this agent",
            ),
            rx.tooltip(
                rx.icon_button(
                    rx.icon(rx.cond(ChatState.voice_enabled, "volume-2", "volume-x")),
                    variant=rx.cond(ChatState.voice_enabled, "solid", "ghost"),
                    size="3",
                    on_click=ChatState.toggle_voice,
                    aria_label="Toggle voice output",
                ),
                content=rx.cond(
                    ChatState.voice_enabled,
                    "Voice output on",
                    "Voice output off",
                ),
            ),
            spacing="3",
            align="center",
            padding="16px",
            border_bottom="1px solid var(--gray-5)",
        ),
        # Personality preview (collapsible section under header)
        rx.cond(
            (ChatState.current_agent_def["traits"] != "")
            | (ChatState.current_agent_def["dispositions"] != "")
            | (ChatState.current_agent_def["guidelines"] != ""),
            rx.flex(
                _personality_section("Traits:", ChatState.current_agent_def["traits"]),
                _personality_section("Dispositions:", ChatState.current_agent_def["dispositions"]),
                _personality_section("Guidelines:", ChatState.current_agent_def["guidelines"]),
                direction="column",
                spacing="1",
                padding_x="16px",
                padding_y="8px",
                bg="var(--gray-2)",
                border_bottom="1px solid var(--gray-5)",
            ),
        ),
        # Promotion toast
        rx.box(_promotion_toast(), padding_x="16px", padding_top="8px"),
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

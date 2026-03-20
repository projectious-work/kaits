"""Chat interface component — message list, input, voice orb, and promotion toast."""

import reflex as rx

from kaits.state.chat import ChatState
from kaits.state.creator import CreatorState


def message_bubble(msg: dict[str, str]) -> rx.Component:
    """A single chat message bubble with optional tool-use trace indicator.

    Args:
        msg: Message dict containing ``role``, ``content``, ``trace_count``,
            ``trace_summary``, and ``msg_index`` keys.

    Returns:
        A Reflex component rendering the message and, for assistant messages
        that used tools, a compact trace row below the bubble.
    """
    is_user = msg["role"] == "user"
    has_traces = msg["trace_count"] != "0"
    return rx.flex(
        rx.box(
            rx.markdown(msg["content"]),
            padding="12px 16px",
            border_radius="12px",
            max_width="80%",
            bg=rx.cond(is_user, "var(--accent-3)", "var(--gray-3)"),
        ),
        # Tool trace indicator — only shown for assistant messages that used tools.
        rx.cond(
            (~is_user) & has_traces,
            rx.flex(
                rx.icon("wrench", size=12, color="var(--gray-9)"),
                rx.text(
                    msg["trace_count"],
                    " tool call",
                    rx.cond(msg["trace_count"] != "1", "s", ""),
                    size="1",
                    color="var(--gray-9)",
                ),
                rx.text(
                    " — ",
                    msg["trace_summary"],
                    size="1",
                    color="var(--gray-8)",
                    style={
                        "max_width": "300px",
                        "overflow": "hidden",
                        "text_overflow": "ellipsis",
                        "white_space": "nowrap",
                    },
                ),
                spacing="1",
                align="center",
                padding="4px 16px",
                max_width="80%",
            ),
        ),
        justify=rx.cond(is_user, "end", "start"),
        direction="column",
        width="100%",
        spacing="1",
    )


def chat_messages() -> rx.Component:
    """Scrollable list of chat messages."""
    return rx.scroll_area(
        rx.flex(
            rx.foreach(ChatState.messages_with_traces, message_bubble),
            direction="column",
            spacing="3",
            padding="16px",
            width="100%",
        ),
        flex="1",
        width="100%",
    )


def _voice_orb() -> rx.Component:
    """Prominent voice input button with visual feedback."""
    return rx.box(
        rx.icon_button(
            rx.icon(
                rx.cond(ChatState.is_listening, "mic-off", "mic"),
                size=20,
            ),
            size="4",
            variant=rx.cond(ChatState.is_listening, "solid", "outline"),
            color_scheme=rx.cond(ChatState.is_listening, "red", "blue"),
            disabled=ChatState.processing,
            on_click=ChatState.start_listening,
            aria_label="Voice input",
            style={
                "border_radius": "50%",
                "width": "48px",
                "height": "48px",
                "animation": rx.cond(
                    ChatState.is_listening,
                    "pulse 1.5s ease-in-out infinite",
                    "none",
                ),
            },
        ),
    )


def _speaking_indicator() -> rx.Component:
    """Visual indicator when TTS is actively speaking."""
    return rx.cond(
        ChatState.is_speaking,
        rx.flex(
            rx.icon("volume-2", size=14, color="var(--accent-9)"),
            rx.text("Speaking...", size="1", color_scheme="blue"),
            spacing="1",
            align="center",
            padding_x="8px",
            padding_y="4px",
            bg="var(--accent-3)",
            border_radius="12px",
            style={"animation": "pulse 2s ease-in-out infinite"},
        ),
    )


def chat_input() -> rx.Component:
    """Message input with voice orb and send button."""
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
            _voice_orb(),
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
            align="center",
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
            # Speaking indicator
            _speaking_indicator(),
            # Voice toggle (TTS on/off)
            rx.tooltip(
                rx.icon_button(
                    rx.icon(rx.cond(ChatState.voice_enabled, "volume-2", "volume-x")),
                    variant=rx.cond(ChatState.voice_enabled, "solid", "ghost"),
                    color_scheme=rx.cond(ChatState.voice_enabled, "blue", "gray"),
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
            # Edit agent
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

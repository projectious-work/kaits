"""Voice control panel components — mic button, status indicator, transcript (BACK-071)."""

import reflex as rx

from kaits.state.voice import VoiceState


def voice_indicator() -> rx.Component:
    """Small voice status indicator for the chat header."""
    return rx.cond(
        VoiceState.is_voice_active,
        rx.flex(
            rx.box(
                width="8px",
                height="8px",
                border_radius="50%",
                bg=rx.cond(
                    VoiceState.voice_mode == "listening",
                    "var(--red-9)",
                    rx.cond(
                        VoiceState.voice_mode == "speaking",
                        "var(--green-9)",
                        "var(--orange-9)",
                    ),
                ),
                animation="subtle-pulse 1.5s ease-in-out infinite",
            ),
            rx.text(
                VoiceState.voice_mode,
                size="1",
                color="var(--gray-11)",
            ),
            spacing="1",
            align="center",
        ),
        rx.fragment(),
    )


def voice_button() -> rx.Component:
    """Mic toggle button for the chat interface."""
    return rx.icon_button(
        rx.icon(
            rx.cond(VoiceState.is_voice_active, "mic-off", "mic"),
            size=16,
        ),
        variant=rx.cond(VoiceState.is_voice_active, "solid", "ghost"),
        color_scheme=rx.cond(VoiceState.is_voice_active, "red", "gray"),
        size="2",
        on_click=rx.cond(
            VoiceState.is_voice_active,
            VoiceState.stop_voice,
            VoiceState.start_listening,
        ),
        aria_label="Toggle voice",
    )


def voice_panel() -> rx.Component:
    """Voice control panel with status and transcript display."""
    return rx.cond(
        VoiceState.is_voice_active,
        rx.flex(
            voice_indicator(),
            rx.cond(
                VoiceState.last_transcript != "",
                rx.text(
                    VoiceState.last_transcript,
                    size="1",
                    color="var(--gray-11)",
                    max_width="200px",
                    overflow="hidden",
                    text_overflow="ellipsis",
                    white_space="nowrap",
                ),
                rx.fragment(),
            ),
            rx.button(
                "Stop",
                size="1",
                variant="soft",
                color_scheme="red",
                on_click=VoiceState.stop_voice,
            ),
            spacing="2",
            align="center",
            padding="4px 8px",
            bg="var(--gray-3)",
            border_radius="var(--radius-2)",
        ),
        rx.fragment(),
    )

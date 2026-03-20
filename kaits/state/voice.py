"""Voice channel state — manages voice mode, connection, and transcripts (BACK-071)."""

import reflex as rx

from kaits.config import settings
from kaits.voice.config import VoiceConfig


class VoiceState(rx.State):
    """Voice channel state — manages voice mode, connection, and transcripts."""

    voice_mode: str = "off"  # "off" | "listening" | "speaking" | "processing"
    voice_backend: str = "web_speech"  # "web_speech" | "livekit"
    room_token: str = ""
    last_transcript: str = ""
    last_response: str = ""
    stt_supported: bool = True
    tts_supported: bool = True

    @rx.var
    def is_voice_active(self) -> bool:
        """Whether voice is currently active (any mode except off)."""
        return self.voice_mode != "off"

    @rx.var
    def livekit_available(self) -> bool:
        """Whether LiveKit credentials are configured."""
        config = VoiceConfig.from_settings(settings)
        return config.livekit_available

    def start_listening(self) -> None:
        """Switch to listening mode."""
        self.voice_mode = "listening"

    def stop_voice(self) -> None:
        """Turn off voice mode."""
        self.voice_mode = "off"
        self.last_transcript = ""

    def set_transcript(self, text: str) -> None:
        """Set transcript from STT result."""
        self.last_transcript = text
        self.voice_mode = "processing"

    def set_response(self, text: str) -> None:
        """Set response for TTS playback."""
        self.last_response = text
        self.voice_mode = "speaking"

    def finish_speaking(self) -> None:
        """Called when TTS finishes."""
        self.voice_mode = "off"

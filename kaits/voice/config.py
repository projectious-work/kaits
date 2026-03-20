"""Voice channel configuration — VoiceConfig dataclass (BACK-071)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kaits.config import Settings


@dataclass
class VoiceConfig:
    """Voice channel configuration."""

    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""
    stt_provider: str = "web_speech"  # "web_speech" | "livekit"
    tts_provider: str = "web_speech"  # "web_speech" | "livekit"

    @property
    def livekit_available(self) -> bool:
        """Check if LiveKit credentials are configured."""
        return bool(self.livekit_url and self.livekit_api_key and self.livekit_api_secret)

    @classmethod
    def from_settings(cls, settings: Settings) -> VoiceConfig:
        """Create from application Settings."""
        return cls(
            livekit_url=settings.livekit_url,
            livekit_api_key=settings.livekit_api_key,
            livekit_api_secret=settings.livekit_api_secret,
        )

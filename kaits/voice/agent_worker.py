"""LiveKit Agents SDK worker stub — STT→LLM→TTS pipeline (BACK-071).

This module provides a stub implementation for the LiveKit voice agent worker.
When the LiveKit Agents SDK is available, this will connect STT→LLM→TTS in a
real-time voice pipeline. For now, it defines the interface and falls back to
a no-op when LiveKit is not installed.
"""

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class VoiceAgentConfig:
    """Configuration for a voice agent worker."""

    agent_name: str
    room_name: str
    model_provider: str = "anthropic"
    model_name: str = "claude-haiku-4-5-20251001"
    system_prompt: str = ""
    stt_provider: str = "web_speech"
    tts_provider: str = "web_speech"


class VoiceAgentWorker:
    """Voice agent worker — manages a voice conversation with an agent.

    When LiveKit SDK is available, connects to a LiveKit room and runs an
    STT→LLM→TTS pipeline. Otherwise, operates in Web Speech fallback mode
    where STT/TTS happen in the browser.
    """

    def __init__(self, config: VoiceAgentConfig) -> None:
        self.config = config
        self._running = False
        self._livekit_available = self._check_livekit()

    @staticmethod
    def _check_livekit() -> bool:
        """Check if LiveKit Agents SDK is importable."""
        try:
            import livekit  # noqa: F401

            return True
        except ImportError:
            return False

    @property
    def is_running(self) -> bool:
        """Whether the worker is currently running."""
        return self._running

    @property
    def mode(self) -> str:
        """Return current operating mode."""
        return "livekit" if self._livekit_available else "web_speech"

    async def start(self) -> None:
        """Start the voice agent worker."""
        if self._running:
            logger.warning("Voice worker already running for %s", self.config.agent_name)
            return
        self._running = True
        logger.info("Voice worker started for %s (mode=%s)", self.config.agent_name, self.mode)

    async def stop(self) -> None:
        """Stop the voice agent worker."""
        self._running = False
        logger.info("Voice worker stopped for %s", self.config.agent_name)

    async def process_transcript(self, transcript: str) -> str:
        """Process a speech transcript through the LLM and return response text.

        In web_speech mode, this is called by the Reflex frontend after STT.
        The response text is then sent back to the frontend for TTS.

        Args:
            transcript: Text recognised from speech input.

        Returns:
            LLM response text suitable for TTS playback.
        """
        if not transcript.strip():
            return ""

        # Import here to avoid circular imports
        from kaits.providers import get_provider

        provider = get_provider(self.config.model_provider, base_url=None)

        # Collect the full response from the stream
        response_parts: list[str] = []
        async for chunk in provider.stream(
            model=self.config.model_name,
            system=self.config.system_prompt
            or f"You are {self.config.agent_name}, a voice assistant. Keep responses concise and conversational.",
            messages=[{"role": "user", "content": transcript}],
        ):
            response_parts.append(chunk)

        return "".join(response_parts)

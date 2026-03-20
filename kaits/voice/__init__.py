"""Voice channel package — LiveKit integration with Web Speech API fallback (BACK-071)."""

from kaits.voice.agent_worker import VoiceAgentConfig, VoiceAgentWorker
from kaits.voice.config import VoiceConfig
from kaits.voice.fallback import web_speech_recognition_script, web_speech_synthesis_script
from kaits.voice.token_service import generate_room_token, verify_room_token

__all__ = [
    "VoiceAgentConfig",
    "VoiceAgentWorker",
    "VoiceConfig",
    "generate_room_token",
    "verify_room_token",
    "web_speech_recognition_script",
    "web_speech_synthesis_script",
]

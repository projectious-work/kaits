"""Room token generation and verification for LiveKit voice channels (BACK-071)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kaits.voice.config import VoiceConfig

logger = logging.getLogger(__name__)


def generate_room_token(
    agent_name: str,
    user_identity: str,
    config: VoiceConfig,
    room_name: str | None = None,
    ttl_seconds: int = 3600,
) -> str:
    """Generate a JWT-like token for LiveKit room access.

    If LiveKit is not available, returns empty string.
    Uses a simple HMAC-based token for now (actual LiveKit SDK token
    generation requires the livekit-api package which may not be installed).

    Args:
        agent_name: Name of the agent joining the room.
        user_identity: Identity of the user/participant.
        config: VoiceConfig with LiveKit credentials.
        room_name: Room name; defaults to ``voice-{agent_name}``.
        ttl_seconds: Token lifetime in seconds (default: 3600).

    Returns:
        Signed token string, or empty string if LiveKit is not configured.
    """
    if not config.livekit_available:
        return ""

    if room_name is None:
        room_name = f"voice-{agent_name}"

    now = int(time.time())
    payload = {
        "room": room_name,
        "identity": user_identity,
        "agent": agent_name,
        "exp": now + ttl_seconds,
        "iat": now,
    }

    # Simple HMAC token (will be replaced with livekit-api AccessToken when available)
    payload_json = json.dumps(payload, sort_keys=True)
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode()).decode()
    signature = hmac.new(
        config.livekit_api_secret.encode(),
        payload_b64.encode(),
        hashlib.sha256,
    ).hexdigest()

    return f"{payload_b64}.{signature}"


def verify_room_token(token: str, config: VoiceConfig) -> dict | None:
    """Verify and decode a room token.

    Args:
        token: Token string previously returned by ``generate_room_token``.
        config: VoiceConfig with LiveKit credentials for signature verification.

    Returns:
        Decoded payload dict, or ``None`` if token is invalid or expired.
    """
    if not token or not config.livekit_available:
        return None

    parts = token.split(".", 1)
    if len(parts) != 2:
        return None

    payload_b64, signature = parts
    expected = hmac.new(
        config.livekit_api_secret.encode(),
        payload_b64.encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected):
        return None

    try:
        payload_json = base64.urlsafe_b64decode(payload_b64.encode()).decode()
        payload = json.loads(payload_json)
    except (ValueError, json.JSONDecodeError):
        return None

    if payload.get("exp", 0) < time.time():
        return None  # expired

    return payload

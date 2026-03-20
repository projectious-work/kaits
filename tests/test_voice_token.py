"""Tests for room token generation and verification (BACK-071)."""

from __future__ import annotations

import pytest

from kaits.voice.config import VoiceConfig
from kaits.voice.token_service import generate_room_token, verify_room_token


@pytest.fixture
def config() -> VoiceConfig:
    return VoiceConfig(
        livekit_url="wss://test.livekit.io",
        livekit_api_key="testkey",
        livekit_api_secret="testsecret",
    )


@pytest.fixture
def empty_config() -> VoiceConfig:
    return VoiceConfig()


class TestGenerateRoomToken:
    def test_generate_token_returns_string(self, config):
        token = generate_room_token("agent1", "user1", config)
        assert isinstance(token, str)
        assert len(token) > 0
        assert "." in token

    def test_generate_token_no_config_returns_empty(self, empty_config):
        token = generate_room_token("agent1", "user1", empty_config)
        assert token == ""

    def test_generate_token_default_room_name(self, config):
        token = generate_room_token("myagent", "user1", config)
        payload = verify_room_token(token, config)
        assert payload is not None
        assert payload["room"] == "voice-myagent"

    def test_generate_token_custom_room_name(self, config):
        token = generate_room_token("agent1", "user1", config, room_name="custom-room")
        payload = verify_room_token(token, config)
        assert payload is not None
        assert payload["room"] == "custom-room"


class TestVerifyRoomToken:
    def test_verify_valid_token(self, config):
        token = generate_room_token("agent1", "user1", config)
        payload = verify_room_token(token, config)
        assert payload is not None
        assert payload["agent"] == "agent1"
        assert payload["identity"] == "user1"

    def test_verify_invalid_signature(self, config):
        token = generate_room_token("agent1", "user1", config)
        # Tamper with the signature
        parts = token.split(".", 1)
        bad_token = parts[0] + ".invalidsignature"
        assert verify_room_token(bad_token, config) is None

    def test_verify_expired_token(self, config):
        # Generate a token that expires immediately (in the past)
        token = generate_room_token("agent1", "user1", config, ttl_seconds=-1)
        assert verify_room_token(token, config) is None

    def test_verify_malformed_token(self, config):
        assert verify_room_token("notavalidtoken", config) is None
        assert verify_room_token("", config) is None

    def test_verify_returns_none_without_config(self, empty_config):
        # Even if token format is valid, no config means None
        assert verify_room_token("payload.sig", empty_config) is None

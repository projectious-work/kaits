"""Tests for VoiceConfig dataclass (BACK-071)."""

from __future__ import annotations

from unittest.mock import MagicMock

from kaits.voice.config import VoiceConfig


class TestVoiceConfigDefaults:
    def test_voice_config_defaults(self):
        config = VoiceConfig()
        assert config.livekit_url == ""
        assert config.livekit_api_key == ""
        assert config.livekit_api_secret == ""
        assert config.stt_provider == "web_speech"
        assert config.tts_provider == "web_speech"

    def test_livekit_available_true(self):
        config = VoiceConfig(
            livekit_url="wss://my.livekit.io",
            livekit_api_key="key123",
            livekit_api_secret="secret456",
        )
        assert config.livekit_available is True

    def test_livekit_available_false_missing_url(self):
        config = VoiceConfig(livekit_api_key="key", livekit_api_secret="secret")
        assert config.livekit_available is False

    def test_livekit_available_false_empty(self):
        config = VoiceConfig()
        assert config.livekit_available is False

    def test_from_settings(self):
        mock_settings = MagicMock()
        mock_settings.livekit_url = "wss://my.livekit.io"
        mock_settings.livekit_api_key = "mykey"
        mock_settings.livekit_api_secret = "mysecret"

        config = VoiceConfig.from_settings(mock_settings)

        assert config.livekit_url == "wss://my.livekit.io"
        assert config.livekit_api_key == "mykey"
        assert config.livekit_api_secret == "mysecret"
        assert config.livekit_available is True

    def test_from_settings_empty(self):
        mock_settings = MagicMock()
        mock_settings.livekit_url = ""
        mock_settings.livekit_api_key = ""
        mock_settings.livekit_api_secret = ""

        config = VoiceConfig.from_settings(mock_settings)

        assert config.livekit_available is False

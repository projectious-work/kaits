"""Tests for VoiceAgentWorker (BACK-071)."""

from __future__ import annotations

import logging

import pytest

from kaits.voice.agent_worker import VoiceAgentConfig, VoiceAgentWorker


@pytest.fixture
def config() -> VoiceAgentConfig:
    return VoiceAgentConfig(agent_name="alice", room_name="voice-alice")


class TestWorkerDefaults:
    def test_worker_defaults(self, config):
        worker = VoiceAgentWorker(config)
        assert worker.config.agent_name == "alice"
        assert worker.config.room_name == "voice-alice"
        assert worker.config.model_provider == "anthropic"
        assert worker.config.model_name == "claude-haiku-4-5-20251001"
        assert worker.config.stt_provider == "web_speech"
        assert worker.config.tts_provider == "web_speech"

    def test_worker_mode_web_speech(self, config):
        """With no LiveKit package installed, mode should be web_speech."""
        worker = VoiceAgentWorker(config)
        # livekit is not installed in test environment
        assert worker.mode == "web_speech"
        assert worker._livekit_available is False

    def test_worker_is_running_initially_false(self, config):
        worker = VoiceAgentWorker(config)
        assert worker.is_running is False


class TestWorkerLifecycle:
    async def test_worker_start_stop(self, config):
        worker = VoiceAgentWorker(config)
        await worker.start()
        assert worker.is_running is True
        await worker.stop()
        assert worker.is_running is False

    async def test_worker_is_running(self, config):
        worker = VoiceAgentWorker(config)
        assert worker.is_running is False
        await worker.start()
        assert worker.is_running is True

    async def test_worker_start_twice_warns(self, config, caplog):
        worker = VoiceAgentWorker(config)
        await worker.start()
        with caplog.at_level(logging.WARNING, logger="kaits.voice.agent_worker"):
            await worker.start()
        assert "already running" in caplog.text
        await worker.stop()

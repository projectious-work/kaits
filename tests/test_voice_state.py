"""Tests for VoiceState (BACK-071)."""

from __future__ import annotations

from kaits.state.voice import VoiceState


def _make_state() -> VoiceState:
    return VoiceState()  # type: ignore[call-arg]


class TestVoiceStateDefaults:
    def test_voice_state_defaults(self):
        state = _make_state()
        assert state.voice_mode == "off"
        assert state.voice_backend == "web_speech"
        assert state.room_token == ""
        assert state.last_transcript == ""
        assert state.last_response == ""
        assert state.stt_supported is True
        assert state.tts_supported is True


class TestVoiceStateTransitions:
    def test_start_listening(self):
        state = _make_state()
        state.start_listening()
        assert state.voice_mode == "listening"

    def test_stop_voice_resets_mode_and_transcript(self):
        state = _make_state()
        state.voice_mode = "listening"
        state.last_transcript = "hello world"
        state.stop_voice()
        assert state.voice_mode == "off"
        assert state.last_transcript == ""

    def test_set_transcript(self):
        state = _make_state()
        state.voice_mode = "listening"
        state.set_transcript("what time is it")
        assert state.last_transcript == "what time is it"
        assert state.voice_mode == "processing"

    def test_set_response(self):
        state = _make_state()
        state.set_response("It is 3 pm.")
        assert state.last_response == "It is 3 pm."
        assert state.voice_mode == "speaking"

    def test_finish_speaking(self):
        state = _make_state()
        state.voice_mode = "speaking"
        state.finish_speaking()
        assert state.voice_mode == "off"

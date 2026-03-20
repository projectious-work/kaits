"""Tests for Web Speech API fallback scripts and voice UI components (BACK-071)."""

from __future__ import annotations

import reflex as rx

from kaits.components.voice_panel import voice_button, voice_indicator, voice_panel
from kaits.voice.fallback import web_speech_recognition_script, web_speech_synthesis_script


class TestWebSpeechScripts:
    def test_recognition_script_returns_component(self):
        component = web_speech_recognition_script()
        assert component is not None
        assert isinstance(component, rx.Component)

    def test_synthesis_script_returns_component(self):
        component = web_speech_synthesis_script()
        assert component is not None
        assert isinstance(component, rx.Component)


class TestVoicePanelComponents:
    def test_voice_button_returns_component(self):
        component = voice_button()
        assert component is not None
        assert isinstance(component, rx.Component)

    def test_voice_panel_returns_component(self):
        component = voice_panel()
        assert component is not None
        assert isinstance(component, rx.Component)

    def test_voice_indicator_returns_component(self):
        component = voice_indicator()
        assert component is not None
        assert isinstance(component, rx.Component)

"""Web Speech API JavaScript helpers — STT and TTS fallback (BACK-071).

Provides Reflex script components that inject browser-native speech recognition
and synthesis APIs into the kaits frontend. Used when LiveKit is not available.
"""

import reflex as rx


def web_speech_recognition_script() -> rx.Component:
    """Script enabling browser-native speech recognition (STT).

    Returns:
        Reflex script component that installs ``window.kaitsSTT`` with
        ``start()``, ``stop()``, and ``isSupported()`` methods.
    """
    return rx.script("""
        window.kaitsSTT = {
            recognition: null,
            active: false,

            start: function(onResult, onEnd) {
                const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
                if (!SR) { console.warn('Speech Recognition not supported'); return false; }

                this.recognition = new SR();
                this.recognition.continuous = false;
                this.recognition.interimResults = true;
                this.recognition.lang = 'en-US';

                this.recognition.onresult = function(event) {
                    const last = event.results[event.results.length - 1];
                    if (last.isFinal && onResult) {
                        onResult(last[0].transcript);
                    }
                };

                this.recognition.onend = function() {
                    window.kaitsSTT.active = false;
                    if (onEnd) onEnd();
                };

                this.recognition.onerror = function(event) {
                    console.warn('STT error:', event.error);
                    window.kaitsSTT.active = false;
                };

                this.recognition.start();
                this.active = true;
                return true;
            },

            stop: function() {
                if (this.recognition && this.active) {
                    this.recognition.stop();
                    this.active = false;
                }
            },

            isSupported: function() {
                return !!(window.SpeechRecognition || window.webkitSpeechRecognition);
            }
        };
    """)


def web_speech_synthesis_script() -> rx.Component:
    """Script enabling browser-native speech synthesis (TTS).

    Returns:
        Reflex script component that installs ``window.kaitsTTS`` with
        ``speak()``, ``stop()``, ``isSupported()``, and ``getVoices()`` methods.
    """
    return rx.script("""
        window.kaitsTTS = {
            speaking: false,

            speak: function(text, voice, rate) {
                if (!('speechSynthesis' in window)) {
                    console.warn('Speech Synthesis not supported');
                    return false;
                }

                window.speechSynthesis.cancel();  // stop any current speech

                const utterance = new SpeechSynthesisUtterance(text);
                utterance.rate = rate || 1.0;

                if (voice) {
                    const voices = window.speechSynthesis.getVoices();
                    const match = voices.find(v => v.name === voice);
                    if (match) utterance.voice = match;
                }

                utterance.onstart = () => { window.kaitsTTS.speaking = true; };
                utterance.onend = () => { window.kaitsTTS.speaking = false; };
                utterance.onerror = () => { window.kaitsTTS.speaking = false; };

                window.speechSynthesis.speak(utterance);
                return true;
            },

            stop: function() {
                window.speechSynthesis.cancel();
                this.speaking = false;
            },

            isSupported: function() {
                return 'speechSynthesis' in window;
            },

            getVoices: function() {
                if (!('speechSynthesis' in window)) return [];
                return window.speechSynthesis.getVoices().map(v => ({
                    name: v.name, lang: v.lang, default: v.default
                }));
            }
        };
    """)

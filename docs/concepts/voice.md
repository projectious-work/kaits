# Voice Interaction

Voice is a first-class interaction mode in kaits. You can speak to agents instead of typing, and hear their responses read aloud. This lowers the friction of describing complex goals — speaking is faster and more natural than typing for many interactions.

## Speech Input (STT)

Click the microphone button in the chat input area to start recording. Speak your message, then click again to stop. The transcript appears in the text field and is submitted automatically.

Speech-to-text uses the [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API) (`SpeechRecognition`) built into the browser. No audio is sent to kaits's server — recognition happens locally in the browser.

!!! info "Browser support"
    The Web Speech API for speech recognition is supported in Chromium-based browsers (Chrome, Edge, Arc) and Safari 14.1+. It is **not supported** in Firefox. If the microphone button is disabled or non-functional, check that you are using a supported browser and have granted microphone permissions.

## Text-to-Speech (TTS)

A voice toggle in the chat header enables spoken output. When active, each agent response is read aloud after it finishes streaming.

Text-to-speech uses the Web Speech API (`SpeechSynthesis`) built into the browser. The browser's default voice and language settings are used. No audio processing occurs on the server.

!!! tip "Voice selection"
    Browser TTS voice quality varies by platform. On macOS and iOS, Siri voices are used. On Windows, Microsoft voices are used. You can change the voice via your operating system's accessibility or speech settings — the browser inherits those selections.

## No Server-Side Processing

Both STT and TTS run entirely in the browser. kaits's Python backend is not involved in audio capture, recognition, or playback. This means:

- No audio data leaves your device.
- Voice works offline for recognition (browser-dependent) and always for playback.
- There are no additional API keys or cloud services required for voice.

## Limitations

- Recognition accuracy depends on the browser and ambient noise.
- TTS reads the full response text, including code blocks and Markdown syntax. Responses with heavy formatting may sound awkward when read aloud.
- Voice controls are visually lightweight in the current release. A more prominent voice-first interface is planned (see DEC-022, Phase C).

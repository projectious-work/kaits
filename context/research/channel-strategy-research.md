# Channel Strategy, Game-Engine UI, Security & Deployment Research

**Date:** 2026-03-19
**Author:** Researcher agent
**Backlog refs:** BACK-049 (Telegram), BACK-041 (multi-channel), vision alignment
**Status:** Research spike — informs architecture decisions

---

## Table of Contents

1. [A. Channel Strategy: Telegram vs Own Interface](#a-channel-strategy)
   - [A1. Telegram](#a1-telegram)
   - [A2. Other Platforms](#a2-other-platforms)
   - [A3. Own Interface](#a3-own-interface)
   - [A4. Voice-First Natural Conversation](#a4-voice-first-natural-conversation)
2. [B. Game-Engine UI Assessment](#b-game-engine-ui-assessment)
   - [B5. Cities: Skylines / Stellaris UI Pattern](#b5-citiesskylinesstellaris-ui-pattern)
   - [B6. Tech Stack Alternatives to Reflex](#b6-tech-stack-alternatives-to-reflex)
   - [B7. Hybrid Approach](#b7-hybrid-approach)
   - [B8. Assessment Matrix](#b8-assessment-matrix)
3. [C. OpenClaw Security](#c-openclaw-security)
   - [C9. IronClaw](#c9-ironclaw)
   - [C10. Secure Agent Execution Landscape](#c10-secure-agent-execution-landscape)
4. [D. Kubernetes Deployment](#d-kubernetes-deployment)
   - [D11. Agent Orchestration on K8s](#d11-agent-orchestration-on-k8s)
   - [D12. kaits on K8s](#d12-kaits-on-k8s)
5. [E. Recommendation](#e-recommendation)
   - [E13. Synthesis](#e13-synthesis)

---

## A. Channel Strategy

### A1. Telegram

#### Pros

- **Mature Bot API.** The Telegram Bot API is one of the most feature-rich messaging bot APIs available. It supports inline keyboards, custom reply markup, media handling, payments, mini-apps (WebApps), and a fully documented HTTP API ([Telegram Bot API docs](https://core.telegram.org/bots/api)).
- **aiogram 3.x is actively maintained.** The Python framework aiogram is at v3.26.0 (March 2026), fully async (asyncio + aiohttp), with built-in FSM state management, middleware, webhook support, and Python 3.10+ typing. It tracks Telegram Bot API updates within days of release ([aiogram docs](https://docs.aiogram.dev/), [PyPI](https://pypi.org/project/aiogram/)).
- **Large user base.** Telegram has 900M+ monthly active users globally. Bot discovery is frictionless — users can interact via a link or inline search without installing anything new.
- **WebApp support.** Telegram Mini Apps allow embedding web UIs inside Telegram, including the kaits dashboard itself. This enables a hybrid approach where the bot handles conversation and the WebApp handles rich UI.
- **Free infrastructure.** No per-message fees, no conversation charges, no hosting costs for the bot API itself.

#### Cons

- **External dependency and platform risk.** Telegram controls the API, rate limits, and terms of service. Policy changes can break bots without recourse. The EU DSA (starting January 2026) introduces new compliance requirements for bot operators on large platforms ([Telegram FAQ](https://core.telegram.org/bots/faq)).
- **Rate limits.** Default: 30 messages/second per bot token (shared across all methods). Paid Broadcasts can increase to 1,000 msg/s but only for broadcasts. Telegram is experimenting with adaptive rate limits based on a hidden bot reputation score (expected 2026-Q3). Regional rate limits for EU DMA compliance are on the roadmap ([Telegram rate limits](https://hfeu-telegram.com/news/telegram-bot-api-rate-limits-explained-856782827/)).
- **Async voice only.** Telegram supports voice messages (recorded audio clips) and voice chats (group calls), but there is no real-time, low-latency voice streaming API for bots. A bot cannot join a voice chat and participate in real-time conversation. This makes voice-first interaction impossible on Telegram alone.
- **Privacy and GDPR concerns.** Telegram hasn't fully disclosed subprocessors or server locations. Bot developers receive user IDs (PII under GDPR). 66% of Telegram users express privacy concerns about bot data handling. Bot developers must self-certify GDPR compliance with no tooling support from Telegram ([Telegram Bot Privacy Policy](https://telegram.org/privacy-tpa), [GDPR concerns](https://dev.to/imthedeveloper/gdpr-and-telegram-bots-26j6)).
- **No data sovereignty.** All messages transit Telegram's servers. For enterprise use cases or sensitive agent operations, this is a deal-breaker. Data cannot be kept on-premises.
- **UI limitations.** Bot UIs are constrained to inline keyboards, text formatting, and media. Complex interactions (forms, drag-and-drop, real-time dashboards) require WebApp escapes, which feel bolted-on.

#### Verdict on Telegram

Telegram is excellent as a **supplementary notification and quick-interaction channel** but inadequate as the **primary interface** for kaits. It cannot support real-time voice, game-like UI, or data sovereignty requirements.

---

### A2. Other Platforms

#### WhatsApp Business API

- **Restrictions (2026).** Meta banned general-purpose AI chatbots from WhatsApp effective January 15, 2026. Only task-specific bots (customer support, product consultation) are permitted. OpenAI, Perplexity, and Microsoft have already shut down their WhatsApp bots ([TechCrunch](https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform/), [Cognativ](https://www.cognativ.com/blogs/post/whatsapp-chatbot-ban-what-it-means-for-ai-and-users-moving-forward/355)).
- **Costs.** Per-template pricing since July 2025: marketing messages up to $0.24/msg, utility/auth messages ~$0.01/msg, service replies free within 24-hour window. Costs are per-message, not per-conversation ([Chatarmin pricing guide](https://chatarmin.com/en/blog/whats-app-api-pricing)).
- **Assessment.** WhatsApp is **disqualified** for kaits. An AI agent orchestrator is definitionally a "general-purpose AI" bot, violating Meta's 2026 terms. Even if permitted, per-message costs would be prohibitive for continuous agent communication, and data flows through Meta's infrastructure.

#### Discord

- **Voice channel API.** Discord bots can join voice channels and both send and receive audio streams. Libraries like discord.py and discord.js support voice connections. Real-time STT + LLM + TTS pipelines have been built on Discord voice channels ([AssemblyAI tutorial](https://www.assemblyai.com/blog/build-a-discord-voice-bot-to-add-chatgpt-to-your-voice-channel), [Gladia tutorial](https://www.gladia.io/blog/how-to-build-a-voice-to-text-discord-bot-with-gladia-real-time-transcription-api)).
- **Pros.** Rich bot ecosystem, voice channel support, markdown formatting, thread support, webhook integrations.
- **Cons.** Gaming-oriented platform perception (may not fit enterprise/professional positioning). 6,000 guilds/bot rate limit. Data transits Discord servers. Audio quality in voice channels is compressed (Opus codec, optimized for gaming, not voice AI). No self-hosting option.
- **Assessment.** Discord is a **viable supplementary channel**, especially for community interaction. Its voice channel support is interesting but audio quality and latency are not optimized for voice AI. Not suitable as primary interface.

#### Matrix/Element (self-hosted)

- **Voice capabilities.** Element Call (built on MatrixRTC + LiveKit) provides end-to-end encrypted voice/video. As of April 2025, self-hosted users must deploy their own MatrixRTC backend ([Element blog](https://element.io/blog/end-to-end-encrypted-voice-and-video-for-self-hosted-community-users/)).
- **Bot support.** Matrix has a mature bot ecosystem (matrix-nio for Python, mautrix libraries). Bots can join rooms, send/receive messages, handle reactions. Bot frameworks exist for LLM integration including text-generation, TTS, and STT.
- **Self-hosting.** Synapse (homeserver) + Element (client) can be fully self-hosted. Complete data sovereignty. Federation is optional.
- **Cons.** Voice bot integration (a bot that joins a MatrixRTC call and speaks/listens in real-time) is not well-supported. MatrixRTC is designed for human-to-human calls, not bot participants. The ecosystem is smaller than Telegram's. Setup complexity is significant.
- **Assessment.** Matrix is the **best third-party option for data sovereignty** but its voice bot integration gap is a significant limitation. Worth monitoring as MatrixRTC matures.

#### Signal

- **No official bot API.** Signal deliberately does not provide a bot API, prioritizing privacy ([Signal docs](https://signal.org/docs/)).
- **Unofficial options.** Community projects like `signalbot` (Python, v0.25.0, March 2026) and `signal-cli`-based tools exist but are fragile and unsupported. They work by registering a real Signal account for the bot ([signalbot PyPI](https://pypi.org/project/signalbot/)).
- **Assessment.** Signal is **not viable** for kaits. No official API, no voice bot support, no rich UI, and unofficial tools risk account bans.

#### Platform Comparison Summary

| Platform | Official Bot API | Voice Bot | Self-Host | Data Sovereignty | Cost | Viability |
|----------|-----------------|-----------|-----------|-----------------|------|-----------|
| Telegram | Excellent | No (async only) | No | No | Free | Supplementary |
| WhatsApp | Restricted | No | No | No | Per-message | Disqualified |
| Discord | Good | Yes (limited) | No | No | Free | Supplementary |
| Matrix | Good | Partial | Yes | Yes | Free | Monitoring |
| Signal | None (unofficial) | No | N/A | N/A | N/A | Not viable |

---

### A3. Own Interface

Building kaits's own interface provides maximum control over UX, voice capabilities, and data sovereignty.

#### WebRTC for Real-Time Voice

WebRTC is the standard transport for real-time voice/video in browsers. It provides:

- **Sub-500ms latency** through UDP-based RTP with adaptive jitter buffers and congestion control ([GetStream blog](https://getstream.io/blog/webrtc-ai-voice-video/)).
- **Built-in echo cancellation** at the browser level — critical for voice AI where the agent's TTS output must not feed back into STT input.
- **P2P and SFU topologies.** Direct browser-to-server connection avoids intermediary hops.
- **Universal browser support.** All modern browsers (Chrome, Firefox, Safari, Edge) support WebRTC natively.

FastRTC (by Hugging Face, released February 2025) simplifies WebRTC development for Python voice AI applications, wrapping the protocol complexity in a high-level API ([FastRTC](https://fastrtc.org/)).

#### PWA (Progressive Web App)

PWAs eliminate the app store dependency while providing near-native capabilities:

- **Installable.** Home screen icon on mobile, taskbar shortcut on desktop. Runs in standalone window without browser chrome.
- **Push notifications.** Fully supported on Android, iOS (since Safari 16.4+), macOS, and Windows. iOS requires the app to be installed to home screen ([PWA push notification guide](https://www.mobiloud.com/blog/pwa-push-notifications)).
- **Offline support.** Service workers cache critical assets and handle background sync.
- **No app store review.** Instant deployment, no 30% revenue cut, no approval delays.
- **Limitations.** Limited access to some native APIs (Bluetooth, NFC, advanced camera on iOS). Push notifications on iOS require home-screen installation ([Codebrand PWA guide](https://www.codebrand.us/blog/progressive-web-apps-pwa-guide-2025/)).

#### Native Apps (React Native / Flutter) vs PWA

| Criteria | PWA | React Native | Flutter |
|----------|-----|-------------|---------|
| Development effort | Low (reuse web code) | Medium | Medium-High |
| Performance | Good (browser-bound) | Near-native | Near-native |
| Native API access | Limited | Full | Full |
| Voice/WebRTC | Native browser support | Via libraries | Via plugins |
| App store presence | Optional | Required | Required |
| Team skill reuse | Python/JS (existing) | JavaScript | Dart (new) |
| Maintenance burden | Single codebase | 1 additional codebase | 1 additional codebase |
| Cost to build | ~$10-30K | ~$50-100K+ | ~$100K+ |

**Assessment:** For kaits's use case (dashboard + voice + game-like UI), a PWA is the right first step. React Native or Flutter should only be considered if a native API gap (e.g., background audio processing, Bluetooth) becomes critical. The team has Python/JS skills; Dart (Flutter) would be an entirely new language to learn ([Flutter vs React Native vs PWA comparison](https://dev.to/sajan_kumarsingh_b556129/cross-platform-mobile-development-react-native-vs-flutter-vs-progressive-web-apps-in-2025-50am)).

#### Self-Hosted Advantages

- **Data sovereignty.** All conversation data, agent state, voice recordings, and LLM interactions stay on infrastructure the user controls. Zero data leaves the perimeter.
- **No rate limits.** The only limits are server capacity.
- **Full control.** UI, voice pipeline, authentication, and deployment are entirely customizable.
- **Compliance.** Simplifies GDPR, HIPAA, SOC 2 compliance by eliminating third-party data processors.
- **No platform risk.** Cannot be shut down by a third party's policy change.

---

### A4. Voice-First Natural Conversation

#### Technical Requirements

A natural voice conversation with an AI agent requires five components in a tight loop:

1. **Streaming STT (Speech-to-Text).** Transcribe user speech in real-time as they speak, not after they finish. Latency target: <300ms from speech to text.
2. **Low-latency LLM inference.** Generate a response within 200-500ms of receiving the transcribed text. Streaming token output is essential.
3. **Streaming TTS (Text-to-Speech).** Begin speaking the response before the full text is generated. First audio chunk should arrive within 200ms of first token.
4. **Full-duplex audio.** Simultaneous send and receive — the user can hear the agent while the agent can hear the user. WebRTC provides this natively.
5. **Interruption handling.** When the user speaks while the agent is talking, the agent must stop, process the interruption, and respond to the new input. This requires VAD (Voice Activity Detection) and barge-in logic.

#### Two Architectural Approaches

**Speech-to-Speech (S2S) models:** A single multimodal model processes audio input and produces audio output directly. Examples: OpenAI `gpt-realtime`, Gemini 2.5 Flash, Qwen3-Omni. Advantages: lowest latency (~300ms end-to-end), most natural prosody. Disadvantages: 10x cost of cascaded pipelines, less control over voice/language, limited model choice ([Softcery architecture comparison](https://softcery.com/lab/ai-voice-agents-real-time-vs-turn-based-tts-stt-architecture)).

**Cascaded STT → LLM → TTS:** Three separate services chained together. Advantages: mix and match best-of-breed components, lower cost, any LLM works. Disadvantages: higher combined latency (500-800ms), three failure points, more complex orchestration ([GetStream speech APIs](https://getstream.io/blog/speech-apis/)).

#### Framework and Platform Comparison

##### OpenAI Realtime API

- **What it is.** OpenAI's hosted S2S API providing bidirectional audio streaming with built-in interruption handling and VAD.
- **Transport.** WebRTC (GA) and WebSocket.
- **Features.** SIP trunking for phone network integration, reusable prompt templates, function calling during voice sessions.
- **Pricing.** gpt-realtime: $32/M audio input tokens, $64/M audio output tokens. gpt-4o-mini-realtime: $10/M audio input, $20/M audio output. At ~150 tokens/minute of speech, a 10-minute conversation costs approximately $0.10-0.15 with mini, $0.50-1.00 with full ([OpenAI pricing](https://openai.com/api/pricing/), [Skywork cost calculator](https://skywork.ai/blog/agent/openai-realtime-api-pricing-2025-cost-calculator/)).
- **Pros.** Lowest latency S2S, excellent voice quality, managed infrastructure.
- **Cons.** Vendor lock-in to OpenAI. Data transits OpenAI servers. No self-hosting. Cost scales linearly with usage.

##### LiveKit

- **What it is.** Open-source real-time communication platform with a dedicated Agents framework for voice AI. Built on WebRTC SFUs ([LiveKit docs](https://docs.livekit.io/agents/), [GitHub](https://github.com/livekit/agents)).
- **Agents SDK.** Python and Node.js. Handles the full STT → LLM → TTS pipeline, turn detection (transformer-based semantic VAD), interruption handling, and LLM orchestration. Native MCP support.
- **Self-hosting.** The entire stack (LiveKit server, agents, TURN/STUN) can be self-hosted. LiveKit server is one of the most widely used open-source WebRTC media servers.
- **Cloud option.** LiveKit Cloud provides managed infrastructure. Free tier: 1,000 minutes/month.
- **Pros.** Fully open-source. Self-hostable. Pluggable STT/LLM/TTS providers. WebRTC-native (best latency). Active community and commercial backing. Agent Builder for no-code prototyping.
- **Cons.** Requires infrastructure management when self-hosted. WebRTC server operation is non-trivial (TURN servers, NAT traversal, TLS certificates).
- **Assessment for kaits.** **Top recommendation.** Aligns with self-hosting vision, Python-native SDK, open-source, and provides the full voice pipeline ([LiveKit vs Vapi comparison](https://modal.com/blog/livekit-vs-vapi-article)).

##### Pipecat (by Daily.co)

- **What it is.** Open-source Python framework for building real-time voice and multimodal conversational agents. 5,000+ GitHub stars, 600+ forks ([Pipecat GitHub](https://github.com/pipecat-ai/pipecat), [pipecat.ai](https://www.pipecat.ai/)).
- **Architecture.** Pipeline-based: audio frames flow through a configurable chain of processors (VAD → STT → LLM → TTS → audio output). 40+ AI service plugins.
- **SDKs.** Python, JavaScript, React, iOS, Android, C++.
- **Transport.** Uses Daily.co's WebRTC infrastructure by default but can be adapted to other transports.
- **Latency.** <500ms end-to-end for cascaded pipeline.
- **Pros.** Excellent developer experience. Pipeline abstraction is intuitive. Multi-platform SDKs. NVIDIA partnership for on-device inference.
- **Cons.** Tighter coupling to Daily.co infrastructure than LiveKit. Less mature self-hosting story.
- **Assessment for kaits.** Strong alternative to LiveKit, especially if Daily.co's managed transport is acceptable ([Neuphonic Pipecat review](https://www.neuphonic.com/blog/pipecat-review-open-source-ai-voice-agents)).

##### Daily.co

- **What it is.** WebRTC infrastructure provider. Powers Pipecat and is also the underlying infrastructure for Vapi.
- **Pricing.** $0.005-0.01/min — 5-10x cheaper than Vapi ([Vapi alternatives](https://synthflow.ai/blog/vapi-ai-alternatives)).
- **Assessment.** Infrastructure layer, not a direct competitor to LiveKit/Pipecat at the framework level.

##### Vapi

- **What it is.** Hosted voice AI platform focused on telephony (phone calls, IVR). Built on Daily.co infrastructure.
- **Architecture.** WebSocket-based (not WebRTC). Proprietary, cloud-only.
- **Pricing.** $0.05/min + provider costs. Binary pricing (Simple/Enterprise).
- **Pros.** Built-in phone number provisioning, SIP trunking, workflow-based call trees.
- **Cons.** Cloud-only. No self-hosting. WebSocket transport adds latency vs WebRTC. Telephony-focused, not optimized for in-app voice.
- **Assessment.** **Not recommended** for kaits. Wrong abstraction level (telephony platform, not voice AI framework). Vendor lock-in conflicts with self-hosting vision ([Vapi review](https://blog.dograh.com/vapi-ai-review-2025-pros-cons-pricing-and-features/)).

#### Voice Technology Decision Matrix

| Criteria | OpenAI Realtime | LiveKit | Pipecat | Vapi |
|----------|----------------|---------|---------|------|
| Self-hostable | No | Yes (fully) | Partially | No |
| Open-source | No | Yes (MIT) | Yes (BSD) | No |
| Python SDK | Yes | Yes | Yes | Yes |
| WebRTC native | Yes | Yes | Yes (via Daily) | No (WebSocket) |
| S2S model support | Yes (native) | Via plugins | Via plugins | Via plugins |
| Cascaded pipeline | N/A | Yes (built-in) | Yes (built-in) | Yes |
| Telephony/SIP | Yes | Yes | Via Daily | Yes (core) |
| Latency (e2e) | ~300ms | ~400-600ms | ~400-600ms | ~600-800ms |
| Cost model | Per-token | Per-minute + self-host | Per-minute + self-host | Per-minute |
| Data sovereignty | No | Yes (self-host) | Partial | No |

**Recommendation:** LiveKit Agents as the primary voice framework, with OpenAI Realtime API as an optional premium backend for S2S when lowest latency is required.

---

## B. Game-Engine UI Assessment

### B5. Cities: Skylines / Stellaris UI Pattern

#### UI Architecture Analysis

Both Cities: Skylines (Colossal Order / Paradox) and Stellaris (Paradox Development Studio) follow a common **"game world center, overlay panels at edges"** pattern used across most simulation/strategy games:

**Central viewport (80-90% of screen):**
- The game world occupies nearly the entire screen. In Cities: Skylines this is an isometric/3D city view; in Stellaris it's a galactic map.
- The viewport is scrollable (pan), zoomable (zoom levels change detail), and rotatable (in 3D games).
- The world itself communicates state through visual cues: building colors, traffic density, fleet movements, territory borders.

**Edge panels and HUD:**
- **Bottom bar:** Primary tool palette (road tools, zone brushes in C:S; fleet commands, diplomacy in Stellaris). Always visible, context-sensitive.
- **Top bar:** Resource summary (money, population, happiness in C:S; minerals, energy, influence in Stellaris). Compact, always visible.
- **Side panels (right or left):** Detail panels that slide in when an entity is selected (building info, planet details). These overlay the world view but are dismissible.
- **Info overlays:** Toggled layers that color-code the world (traffic heat map, power grid in C:S; political map, trade routes in Stellaris). These modify the central viewport rendering rather than adding UI chrome.
- **Notification area:** Top-right corner for alerts, events, and advisors that require attention.

**Source:** [Game UI Database — Cities: Skylines](https://www.gameuidatabase.com/gameData.php?id=526), [Interface In Game — Cities: Skylines](https://interfaceingame.com/games/cities-skylines/), [Stellaris Wiki — UI Overhaul](https://stellaris.paradoxwikis.com/UI_Overhaul_Dynamic)

#### Mapping to kaits

| Game Element | kaits Equivalent |
|-------------|-----------------|
| City/Galaxy world | Virtual office — 2D top-down view of departments, desks, agents moving between them |
| Zoom levels | Office overview (all departments) → department view → individual agent workspace |
| Resource bar (top) | Company KPIs: budget, velocity, XP pool, active tasks, agent count |
| Tool palette (bottom) | Actions: assign task, create agent, trigger process, open settings |
| Detail panel (side) | Agent character sheet, task detail, conversation panel |
| Info overlays | Department boundaries, workload heat map, skill level visualization |
| Notifications | Attention badges (BACK-039), handoff alerts, approval requests |
| Minimap | Org chart or department navigator |

This pattern is **highly appropriate** for kaits because:
1. The virtual office world is the core visual metaphor of the company simulation.
2. Overlay panels handle the CRUD/data operations without leaving the spatial context.
3. It naturally supports the "game you watch and occasionally intervene in" design philosophy.

---

### B6. Tech Stack Alternatives to Reflex

#### Godot 4

- **Engine type.** Open-source (MIT license), general-purpose 2D/3D game engine. GDScript (Python-like) and C# as primary languages ([Godot Engine](https://godotengine.org/), [License](https://godotengine.org/license/)).
- **Community.** 108K+ GitHub stars, 24K+ forks. Contributions doubled after Unity's 2023 pricing controversy. Active Asset Store (beta 2025). One of the top 10 most-starred repos on GitHub ([Godot GitHub](https://github.com/godotengine/godot)).
- **Web export.** Compiles to WebAssembly + WebGL 2.0. WASM binary ~40MB uncompressed, ~5MB with Brotli. Single-threaded export (Godot 4.3+) works without COOP/COEP headers, improving compatibility. C# web export is in prototype stage (GodotCon Boston May 2025) but not production-ready ([Godot web export docs](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html)).
- **2D capabilities.** Excellent. Dedicated 2D rendering pipeline (not projected 3D). Tilemap system, sprite animation, physics, particles, shaders. The 2D engine is one of Godot's strongest differentiators.
- **Web views / forms.** Godot has no built-in HTML rendering or web view component. Displaying forms, data tables, or rich text editing within Godot requires building custom UI in Godot's own control nodes (which lack the polish of web forms) or communicating with an external web page via JavaScript interop.
- **JavaScript interop.** In web export, Godot can call JavaScript functions and vice versa via `JavaScriptBridge`. This enables passing data between the Godot canvas and the surrounding web page.
- **How kaits would look in Godot.** The virtual office world (agents walking, department rooms, visual indicators) would be built in GDScript using Godot's 2D tools. The surrounding web page would handle data panels (task list, agent editor, settings) via a separate web framework. Communication would flow through `JavaScriptBridge` events.

#### Bevy (Rust)

- **Engine type.** Rust-based ECS (Entity Component System) game engine. Open-source (MIT/Apache 2.0). Currently v0.18 (February 2026) ([Bevy](https://bevy.org/), [Medium article](https://medium.com/solo-devs/bevy-in-2025-rusts-game-engine-taking-over-indie-dev-caec2ae50c09)).
- **WASM target.** Bevy compiles to WebAssembly. Same codebase works for desktop and web without modification. Requires optimization for WASM builds (wasm-release profile).
- **Performance.** Excellent. Rust's zero-cost abstractions + ECS architecture delivers high performance. Parallel system scheduling.
- **Learning curve.** Very steep. Requires Rust proficiency (borrow checker, lifetimes, trait system). ECS paradigm is unfamiliar to most web developers. Breaking API changes every ~3 months.
- **Maturity.** Still early-stage. "Important features still missing." No visual editor. Documentation is improving but sparse compared to Godot/Unity.
- **Assessment for kaits.** **Not recommended.** The learning curve is prohibitive for a team with Python/JS skills. Rust expertise is not present. The engine's immaturity would slow development significantly ([Bevy cheat book](https://bevy-cheatbook.github.io/platforms/wasm.html)).

#### Unity

- **Engine type.** Commercial game engine. C#. Dominant in the industry.
- **WebGL export.** Supported but produces large builds (10-50MB+ compressed). Performance varies by browser. Mobile WebGL performance is poor.
- **Licensing (post-2024).** The runtime fee was scrapped after massive developer backlash (1,000+ indie devs signed protest letter, CEO resigned). Current model: subscription-based. Unity Pro: $2,200/year per seat. Enterprise: custom pricing. For a 5-person team: ~$11,550/year ([Unity pricing](https://support.unity.com/hc/en-us/articles/30322080156692), [CG Channel](https://www.cgchannel.com/2024/09/unity-scraps-controversial-runtime-fee-but-raises-prices/)).
- **Assessment for kaits.** **Not recommended.** Licensing costs are unjustified for a 2D office world. WebGL builds are heavy. The engine is designed for AAA/3D — massive overkill for kaits's needs. Trust has been damaged by the runtime fee controversy.

#### Phaser / PixiJS

- **Phaser.** JavaScript/TypeScript 2D game framework. Open-source. WebGL + Canvas rendering. Built-in physics (Arcade, Matter.js). 36K+ GitHub stars. Phaser 4 (full rewrite, WebGPU) in beta as of January 2025 ([Phaser](https://phaser.io/), [GitHub](https://github.com/phaserjs/phaser)).
- **PixiJS.** JavaScript 2D WebGL renderer (not a game framework). 3x smaller (450KB vs 1.2MB) and 2x faster for pure rendering than Phaser. No built-in physics, audio, or input management ([PixiJS](https://pixijs.com/)).
- **React integration.** Phaser has official React + TypeScript templates (Vite-based). An eventbus system bridges React components with Phaser scenes. This enables React handling data UI (forms, tables, settings) while Phaser renders the game world — exactly the hybrid kaits needs ([Phaser React template](https://phaser.io/news/2024/02/official-phaser-3-and-react-template), [Integration guide](https://arokis.me/articles/react-phaser)).
- **Assessment for kaits.** **Strongly recommended for hybrid approach.** Web-native (no WASM compilation), works inside existing web frameworks, JavaScript/TypeScript is a known skill, lightweight, excellent 2D performance.

#### Pygame

- **Engine type.** Python-native 2D game library. Desktop only (SDL-based).
- **Web support.** None. Cannot run in a browser. Pygbag (community project) attempts WASM compilation but is experimental and limited.
- **Assessment for kaits.** **Disqualified.** No web support. kaits is a web application.

---

### B7. Hybrid Approach

The hybrid approach combines a game engine for the spatial viewport with a web framework for data panels.

#### Option 1: Godot WASM embedded in web page

**Architecture:** Godot renders the virtual office world inside a `<canvas>` element. A separate web framework (Reflex, React, or similar) handles the surrounding page: navigation, task panels, agent editor, settings. Communication via `JavaScriptBridge`.

**Pros:**
- Godot's 2D engine is powerful and mature.
- GDScript is Python-like (lower learning curve for the team).
- Full game engine capabilities: tilemap, animation, particles, physics.
- MIT license, no cost.

**Cons:**
- 5MB+ initial download for the WASM binary (before any game assets).
- Two codebases in different languages (GDScript + Python/JS).
- `JavaScriptBridge` is a narrow communication channel — serializing complex state between Godot and the web framework is cumbersome.
- Debugging spans two environments (Godot debugger + browser DevTools).
- Mobile performance of Godot WASM is unproven at scale.
- The Godot web editor is explicitly "not recommended for production."

#### Option 2: Phaser/PixiJS canvas inside Reflex (or React)

**Architecture:** Phaser renders the virtual office world inside a `<canvas>` within the same web page managed by Reflex/React. Data panels are standard web components alongside the canvas. Both share the same JavaScript runtime and can communicate via events, shared state, or React context.

**Pros:**
- **Single runtime.** Everything runs in the browser's JS engine. No WASM boundary.
- **Lightweight.** Phaser is ~1.2MB, PixiJS ~450KB. No 5MB WASM download.
- **Native web integration.** The game canvas and web UI share the DOM. Data flows naturally between them (e.g., clicking an agent sprite in Phaser opens a React panel with agent details).
- **Official React templates.** Phaser provides maintained Vite + React + TypeScript templates with eventbus communication.
- **Faster iteration.** Hot reload works across both game and UI code.
- **Team skills.** JavaScript/TypeScript is closer to the team's existing Python/JS skillset than GDScript.

**Cons:**
- Less powerful than a full game engine: no built-in tilemap editor, particle system is more basic, no animation timeline editor.
- Manual implementation of features that game engines provide out of the box (pathfinding, complex physics).
- Phaser 4 (WebGPU) is still in beta — production should use Phaser 3 for now.

#### Option 3: Full game engine (Godot/Unity) replaces web framework entirely

**Architecture:** The entire kaits UI — world view, panels, forms, settings, chat — is built within the game engine.

**Pros:** Complete visual consistency. No integration overhead.

**Cons:** Game engines are terrible at forms, data tables, rich text editing, and accessibility. Building a CRUD interface in Godot is fighting the tool. No SEO, no progressive enhancement, no standard web accessibility. Deployment is a single WASM blob — no incremental loading.

**Assessment:** **Not recommended.** The data-heavy nature of kaits (task management, agent configuration, conversation history) demands web-native components.

---

### B8. Assessment Matrix

| Criteria | Reflex (current) | Godot WASM | Phaser + Reflex Hybrid | Full Game Engine |
|----------|-----------------|------------|----------------------|-----------------|
| **2D world rendering** | None (no canvas) | Excellent | Good | Excellent |
| **Forms / CRUD** | Excellent | Poor | Excellent (web side) | Poor |
| **Voice integration** | Good (WebRTC) | Complex (JS bridge) | Good (shared runtime) | Complex |
| **Mobile support** | Good (responsive) | Unproven (WASM) | Good (responsive + canvas) | Poor (heavy WASM) |
| **Developer experience** | Excellent (Python) | Good (GDScript) | Good (JS/TS + Python) | Mixed |
| **Deployment complexity** | Low (single app) | High (WASM + web) | Medium (single app) | High (WASM blob) |
| **Initial download size** | ~500KB | ~5MB+ WASM | ~1.5MB | ~10MB+ |
| **Community / ecosystem** | Growing (Reflex) | Large (108K stars) | Large (Phaser 36K) | Varies |
| **Accessibility** | Standard web a11y | Limited | Standard web a11y | Limited |
| **Progressive enhancement** | Yes | No | Yes | No |
| **Animation / particles** | CSS only | Excellent | Good | Excellent |
| **Pathfinding / AI** | None | Built-in | Manual / library | Built-in |
| **License cost** | Free | Free (MIT) | Free | Free-$11K/yr |

**Winner: Phaser + Reflex Hybrid.** This approach preserves kaits's existing Reflex investment for data panels while adding a game-like viewport for the virtual office world. It avoids WASM complexity, keeps everything in a single web runtime, and leverages official Phaser-React integration patterns.

---

## C. OpenClaw Security

### C9. IronClaw

#### What is IronClaw?

IronClaw is a Rust-based reimplementation of the OpenClaw personal AI assistant concept, created by the NEAR AI team with a focus on privacy and security. It was inspired by co-authorship from Llion Jones (co-author of the original Transformer paper "Attention Is All You Need") ([IronClaw GitHub](https://github.com/nearai/ironclaw)).

#### Security Architecture

**WebAssembly sandboxing (not Docker):**
- Every tool/skill runs in an isolated WASM container with zero default access.
- Capability-based permissions: tools must explicitly opt-in for HTTP access, secret handling, and tool invocation.
- Endpoint allowlisting restricts HTTP requests to pre-approved hosts and paths.
- Credential injection at the host boundary — secrets are injected by the host runtime and never directly accessible to WASM code. Leak detection scans request/response payloads for secret patterns.
- Resource constraints limit memory, CPU, and execution time per tool invocation.

**Prompt injection defenses:**
- External content passes through multiple layers: pattern-based detection, content sanitization, and policy enforcement with configurable severity levels (Block/Warn/Review/Sanitize).

**Data protection:**
- All data stored in local PostgreSQL with AES-256-GCM encryption for secrets.
- Full audit logs of tool executions.
- No external analytics or telemetry.

**Multi-channel access:**
- REPL, HTTP webhooks, WASM-based channels (Telegram, Slack), and web gateway (SSE/WebSocket).

#### Architecture Components

| Component | Function |
|-----------|----------|
| Agent Loop | Core message handling, job coordination |
| Scheduler | Parallel execution with priority handling |
| Worker | Job execution with LLM reasoning + tool invocation |
| Orchestrator | Container lifecycle, per-job authentication |
| Web Gateway | Browser interface with real-time streaming |
| Routines Engine | Cron schedules, event triggers, webhooks |

#### IronClaw vs OpenClaw

| Aspect | IronClaw | OpenClaw |
|--------|----------|----------|
| Language | Rust | TypeScript |
| Tool isolation | WASM sandbox (zero-default access) | Docker containers |
| Database | PostgreSQL + pgvector | SQLite |
| Security model | Capability-based permissions | Docker containment |
| Prompt defenses | Multi-layer (pattern + semantic + policy) | Minimal |
| License | Apache 2.0 / MIT | Open-source |

#### Relevance to kaits

IronClaw's architecture validates several kaits design directions:
1. **WASM-based tool isolation** is more lightweight and faster than Docker containers — relevant for kaits's agent tool execution.
2. **Capability-based permissions** align with kaits's autonomy levels (supervised/guided/autonomous).
3. **Routines engine** (cron + triggers + webhooks) parallels kaits's heartbeat scheduler and lifecycle hooks.
4. **Multi-channel access** confirms the pattern of one agent runtime with multiple frontends.

### C10. Secure Agent Execution Landscape

#### OpenClaw Security Assessment (CVE-2026-25253)

A critical academic analysis tested 47 adversarial scenarios across multiple LLM backends on OpenClaw:

- **Sandbox escape:** Only 17% average defense rate across all backends. Even Claude achieved just 33%. Attack vectors: path traversal (`../`), absolute path access, symlink exploitation.
- **Indirect prompt injection:** 17% average defense rate.
- **Privilege escalation:** 8% defense rate.
- **135,000+ exposed instances** found on the public internet, with 50,000+ directly vulnerable to RCE.

The researchers proposed a Human-in-the-Loop (HITL) layered defense achieving 19-92% effective defense rates (Claude with HITL: 91.5%) ([ArXiv paper](https://arxiv.org/html/2603.10387v1), [Aikido blog](https://www.aikido.dev/blog/why-trying-to-secure-openclaw-is-ridiculous)).

**Key lesson for kaits:** Logical sandboxing (file path restrictions within a shared OS) is insufficient. Hardware-level isolation is required for executing untrusted agent code.

#### Isolation Technology Comparison

| Technology | Isolation Level | Boot Time | Memory Overhead | Best For |
|-----------|----------------|-----------|-----------------|----------|
| **Docker (standard)** | Namespace/cgroup | <1s | ~50MB | Trusted code only |
| **gVisor** | User-space kernel | Milliseconds | ~10-30% I/O overhead | Compute-heavy, multi-tenant SaaS |
| **Firecracker microVM** | Hardware (KVM) | ~125ms | <5MB per VM | Multi-tenant, untrusted code |
| **Kata Containers** | Hardware (KVM) | ~200ms | Minimal | K8s-native, regulated industries |
| **WebAssembly** | Language-level | <1ms | <1MB | Tool-level isolation |

Sources: [Northflank sandboxing guide](https://northflank.com/blog/how-to-sandbox-ai-agents), [Edera comparison](https://edera.dev/stories/kata-vs-firecracker-vs-gvisor-isolation-compared), [Northflank comparison](https://northflank.com/blog/kata-containers-vs-firecracker-vs-gvisor)

#### How Existing Platforms Sandbox Agents

| Platform | Isolation Method | Details |
|----------|-----------------|---------|
| **Devin** | Docker + network restrictions | Each agent session runs in a Docker container. Network access is restricted to approved endpoints. Known security risk: shell access enables data exfiltration beyond the immediate codebase ([Pillar Security](https://www.pillar.security/blog/the-hidden-security-risks-of-swe-agents-like-openai-codex-and-devin-ai)). |
| **OpenHands** | Docker-based sandboxing | Each session runs in an isolated container. Lifecycle control, model-agnostic LLM routing. 188+ contributors, $18.8M Series A (Nov 2025). 72% SWE-Bench resolution rate with Claude Sonnet 4.5 ([OpenHands SDK paper](https://arxiv.org/abs/2511.03690)). |
| **SWE-agent** | Docker containers | Isolated execution environment per agent run. |
| **E2B** | Firecracker microVMs | Hardware-level isolation. 150ms startup. Each sandbox gets a dedicated Linux kernel. 24-hour session limits. Pricing: ~$0.05/hour for 1 vCPU. Docker MCP Catalog integration (Dec 2025). Used by ~50% of Fortune 500 ([E2B](https://e2b.dev/), [Docker + E2B](https://www.docker.com/blog/docker-e2b-building-the-future-of-trusted-ai/)). |
| **Modal** | Firecracker-based | Serverless compute. $30/month free tier. GPU pricing: T4 $0.40/hr, H100 $4.47/hr. $87M Series B (Sep 2025), $1.1B valuation ([Modal pricing](https://modal.com/pricing)). |
| **Fly.io Sprites** | Firecracker VMs | Persistent VMs (not ephemeral). 100GB storage. Auto-idle when inactive. Checkpoint & restore. Designed specifically for AI agent workloads (Jan 2026) ([Fly.io Sprites](https://fly.io/blog/code-and-let-live/), [Simon Willison](https://simonwillison.net/2026/Jan/9/sprites-dev/)). |
| **NanoClaw** | Ephemeral Docker | ~3,900 lines. Each session spins up a Docker container, processes the message, and self-destructs ([IBL.ai blog](https://ibl.ai/blog/openclaw-ironclaw-nanoclaw-securing-autonomous-ai-agents)). |

#### Recommended Security Model for kaits

A layered approach combining multiple isolation levels:

1. **Agent tool execution:** WASM sandboxing (IronClaw-style) for lightweight tool calls (web search, file read, API calls). Fast startup (<1ms), minimal overhead.
2. **Code execution:** Firecracker microVM or E2B sandbox for untrusted code generation/execution. Hardware isolation prevents kernel-level escapes.
3. **Network policies:** Allowlist-based HTTP access. Agents cannot make arbitrary network requests.
4. **Credential management:** Host-boundary injection. Secrets never reach agent code directly. Leak detection on all outbound payloads.
5. **Audit logging:** Every tool invocation, file access, and network request is logged to an immutable event log (already aligned with kaits's event sourcing architecture).
6. **Autonomy gating:** kaits's existing supervised/guided/autonomous levels provide a natural HITL layer for high-risk operations.

---

## D. Kubernetes Deployment

### D11. Agent Orchestration on K8s

#### Industry Trend

66% of organizations using generative AI already rely on Kubernetes for some or all of their AI inference workloads (CNCF 2025 survey). The CNCF describes this as "the great migration" toward Kubernetes as the universal platform for AI workloads ([CNCF blog](https://www.cncf.io/blog/2026/03/05/the-great-migration-why-every-ai-platform-is-converging-on-kubernetes/)).

#### Agent Sandbox (Kubernetes SIG)

Google introduced **Agent Sandbox** at KubeCon NA 2025 as a new Kubernetes primitive specifically for AI agent code execution:

- **SandboxTemplate CRD** defines the blueprint: base image, resource limits, security policies, network restrictions.
- **Sandbox CRD** creates instances from templates with lifecycle management.
- **Warm Pool Orchestrator** maintains pre-warmed pods for sub-second startup latency (90% improvement over cold starts).
- Built on gVisor (default) with Kata Containers support for stronger isolation.
- Now a CNCF project under Kubernetes SIG Apps.

Source: [Google Open Source blog](https://opensource.googleblog.com/2025/11/unleashing-autonomous-ai-agents-why-kubernetes-needs-a-new-standard-for-agent-execution.html), [Agent Sandbox GitHub](https://github.com/kubernetes-sigs/agent-sandbox), [InfoQ](https://www.infoq.com/news/2025/12/agent-sandbox-kubernetes/)

#### Kagent (CNCF Sandbox)

**Kagent** is a Kubernetes-native framework for building AI agents, accepted to CNCF Sandbox in May 2025:

- Built-in MCP server with tools for Kubernetes, Istio, Helm, Argo, Prometheus, Grafana, Cilium.
- Agents defined as Kubernetes CRDs.
- Source: [kagent.dev](https://kagent.dev/), [CNCF projects](https://www.cncf.io/projects/kagent/)

#### Per-Agent Resource Management

Best practices for running AI agents as K8s pods:

- **Resource requests/limits:** CPU and memory per agent pod prevent resource contention.
- **Priority classes:** Critical agents (heartbeat scheduler, watchdog) get higher priority than background agents.
- **Network policies:** Per-pod egress rules restrict which APIs/endpoints each agent can access. This implements the allowlist model at the infrastructure level.
- **Horizontal Pod Autoscaler (HPA):** Scale agent workers based on task queue depth.
- **Persistent volumes:** Agent memory and conversation state require persistent storage (PVC or database).

#### Persistent State: SQLite → PostgreSQL Migration

For Kubernetes deployment, SQLite is untenable:
- SQLite uses file-level locking — only one writer at a time.
- Cannot be shared across pods without a shared filesystem (which introduces its own issues).
- No connection pooling, no replication, no point-in-time recovery.

**PostgreSQL migration path:**
1. Use SQLAlchemy (already in kaits via Reflex) to abstract the database layer.
2. Replace SQLite connection string with PostgreSQL connection string in configuration.
3. Schema migration via Alembic (Reflex supports this).
4. Deploy PostgreSQL via Bitnami Helm chart (well-maintained, production-ready) or a managed service (Cloud SQL, RDS, Supabase).
5. Add pgvector extension for agent memory vector search (aligned with IronClaw's approach).

---

### D12. kaits on K8s

#### Current Architecture

```
Single process:
  Reflex (web + state) + SQLite + agent execution
  └── All in one container
```

#### Target K8s Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Kubernetes Cluster                 │
│                                                     │
│  ┌──────────────┐  ┌──────────────┐                │
│  │ Web Tier      │  │ Web Tier      │  (Deployment)  │
│  │ Reflex/React  │  │ Reflex/React  │  stateless     │
│  │ + Phaser      │  │ + Phaser      │  HPA-scaled    │
│  └──────┬───────┘  └──────┬───────┘                │
│         │                  │                        │
│         └────────┬─────────┘                        │
│                  │                                  │
│         ┌────────▼────────┐                        │
│         │   API Gateway    │  (Service)              │
│         │   + WebSocket    │                        │
│         └────────┬────────┘                        │
│                  │                                  │
│    ┌─────────────┼─────────────┐                   │
│    │             │             │                    │
│  ┌─▼──────┐  ┌──▼─────┐  ┌──▼──────┐             │
│  │ Agent   │  │ Agent  │  │ Agent   │  (Deployment) │
│  │ Worker  │  │ Worker │  │ Worker  │  per-agent    │
│  │ Pod     │  │ Pod    │  │ Pod     │  or pooled    │
│  │ (gVisor)│  │(gVisor)│  │(gVisor) │              │
│  └─────────┘  └────────┘  └─────────┘             │
│                  │                                  │
│         ┌────────▼────────┐                        │
│         │   PostgreSQL     │  (StatefulSet)          │
│         │   + pgvector     │                        │
│         └────────┬────────┘                        │
│                  │                                  │
│         ┌────────▼────────┐                        │
│         │  Redis / NATS    │  (for pub/sub,          │
│         │  (optional)      │   task queue)           │
│         └─────────────────┘                        │
│                                                     │
│  ┌──────────────────────┐                          │
│  │  Heartbeat Scheduler  │  (CronJob)               │
│  │  + Process Watchdog   │  runs on interval        │
│  └──────────────────────┘                          │
│                                                     │
│  ┌──────────────────────┐                          │
│  │  LiveKit Server       │  (Deployment)            │
│  │  (voice/WebRTC)       │  or external service     │
│  └──────────────────────┘                          │
└─────────────────────────────────────────────────────┘
```

#### What Needs to Change

| Component | Current | K8s Target | Migration Effort |
|-----------|---------|------------|-----------------|
| Database | SQLite file | PostgreSQL StatefulSet | Medium (SQLAlchemy abstraction exists) |
| Web tier | Single Reflex process | Stateless Deployment + HPA | Medium (session state → Redis/DB) |
| Agent execution | In-process Python | Separate worker pods (gVisor) | High (requires agent SDK refactor) |
| Heartbeat scheduler | In-process timer | CronJob or dedicated controller | Low (extract to standalone script) |
| Voice (future) | Not deployed | LiveKit server Deployment | Medium (new component) |
| State sync | Direct Python state | WebSocket + pub/sub (Redis/NATS) | High (Reflex state model change) |
| Task queue | In-memory | Redis/NATS persistent queue | Medium (new dependency) |
| Configuration | .env file | ConfigMap + Secrets | Low |
| Observability | Structured logging | Prometheus + Grafana + Loki | Medium (add metrics endpoints) |

#### Helm Chart Structure

```
kaits/
├── Chart.yaml
├── values.yaml
├── templates/
│   ├── web-deployment.yaml       # Reflex web tier
│   ├── web-service.yaml
│   ├── web-ingress.yaml
│   ├── agent-worker-deployment.yaml  # Agent execution pods
│   ├── heartbeat-cronjob.yaml    # Heartbeat scheduler
│   ├── postgresql-statefulset.yaml   # Or subchart dependency
│   ├── redis-deployment.yaml     # Task queue + pub/sub
│   ├── livekit-deployment.yaml   # Voice server (optional)
│   ├── networkpolicy.yaml        # Per-component network rules
│   ├── configmap.yaml
│   └── secrets.yaml
└── charts/
    ├── postgresql/               # Bitnami subchart
    └── redis/                    # Bitnami subchart
```

#### Service Mesh for Agent Communication

For inter-agent communication (handoffs, task delegation), a service mesh is optional but beneficial:

- **Istio / Linkerd:** Mutual TLS between agent pods, traffic observability, retry policies.
- **Simpler alternative:** Direct pod-to-pod communication via Kubernetes Services + NetworkPolicy for isolation. This is sufficient for kaits's current scale.
- **Recommended approach:** Start without a service mesh. Use Kubernetes Services + NetworkPolicy. Add Istio only when observability or mTLS requirements demand it.

---

## E. Recommendation

### E13. Synthesis

Given kaits's vision — natural voice conversation, company simulation, game-like UI, enterprise-professional positioning — here are the recommended architectural decisions:

#### 1. Should kaits adopt a game-engine UI?

**Yes, but as a hybrid — Phaser canvas inside the existing web app, not a full game engine replacement.**

- **Phaser + Reflex/React hybrid** is the recommended approach. Phaser renders the virtual office world (2D viewport with agents, departments, visual state indicators) while the web framework handles data panels (task list, agent editor, settings, conversation). Official Phaser-React templates make this integration well-supported.
- **Godot is a strong second choice** if the team wants more powerful 2D tools (tilemap editor, animation timeline, particle system), but the WASM boundary and dual-codebase overhead make it a harder path.
- **Do not replace Reflex entirely.** kaits's data-heavy operations (CRUD, forms, task management) are best served by web-native components. A full game engine UI would regress the UX for these workflows.

**Migration path:**
1. Phase 1: Build a Phaser canvas component within the existing Reflex app, rendering a simple office floor plan with agent avatars.
2. Phase 2: Add interactivity — click agent to open detail panel, visual indicators for task status, department boundaries.
3. Phase 3: Full simulation view — agents moving between departments, workload heat maps, zoom levels.

#### 2. Should kaits build its own voice channel?

**Yes. Use LiveKit as the voice infrastructure.**

- **LiveKit Agents** provides the full pipeline: WebRTC transport, STT, LLM, TTS, turn detection, interruption handling. It is open-source, self-hostable, and has Python/Node.js SDKs.
- **Self-hosting LiveKit** aligns with kaits's data sovereignty requirement. Voice data never leaves the infrastructure.
- **OpenAI Realtime API** can be offered as an optional premium backend for users who want the lowest-latency S2S experience and are willing to trade data sovereignty for quality.
- **Pipecat** is a viable alternative framework, especially if Daily.co's managed transport is acceptable.

**Migration path:**
1. Phase 1: Integrate LiveKit Agents SDK into kaits. Browser-based voice channel with one agent at a time.
2. Phase 2: Multi-agent voice — switch between agents in a single voice session, or conference mode.
3. Phase 3: Push-to-talk mobile PWA integration. Background voice processing.

#### 3. Should kaits integrate Telegram?

**Yes, but as a supplementary channel, not the primary interface.**

- Telegram serves as a **notification and quick-interaction channel**: alerts when agents need approval, task status updates, quick text commands.
- The primary interface remains the kaits web app (PWA) with voice + game-like viewport.
- Implementation via aiogram 3.x is straightforward (BACK-049) and can be completed independently of the voice/UI work.
- **Do not invest in Telegram-exclusive features.** Any interaction available via Telegram must also be available in the web interface.

**Migration path:**
1. Phase 1 (BACK-049): Basic Telegram adapter — notifications, task status, text commands.
2. Phase 2: Bidirectional — approve/reject tasks from Telegram, quick agent chat.
3. Phase 3 (if demand exists): Matrix adapter for self-hosted users who want data sovereignty in their messaging channel too.

#### 4. What is the Kubernetes deployment path?

**Incremental migration from single-process to K8s-native over three phases.**

1. **Phase 1 (now → v0.6): Database abstraction.**
   - Ensure all database access goes through SQLAlchemy with swappable connection strings.
   - Test with PostgreSQL locally.
   - Extract heartbeat scheduler to a standalone process.

2. **Phase 2 (v0.7-0.8): Containerization.**
   - Dockerfile for web tier and agent worker.
   - Docker Compose for local multi-container development.
   - PostgreSQL + Redis as separate containers.
   - Agent workers as separate processes communicating via Redis task queue.

3. **Phase 3 (v1.0+): Kubernetes deployment.**
   - Helm chart with web tier, agent workers, PostgreSQL, Redis, LiveKit.
   - Agent Sandbox CRD integration for isolated agent execution (gVisor/Kata).
   - NetworkPolicy for per-agent network restrictions.
   - HPA for web tier and agent worker scaling.
   - Prometheus + Grafana for observability.

#### 5. What security model?

**Layered defense inspired by IronClaw, adapted to kaits's architecture.**

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Tool execution | WASM sandboxing | Lightweight isolation for API calls, file operations |
| Code execution | Firecracker/E2B/Agent Sandbox | Hardware isolation for generated code |
| Network | K8s NetworkPolicy + allowlists | Restrict agent network access |
| Credentials | Host-boundary injection + leak detection | Prevent secret exfiltration |
| Autonomy | kaits autonomy levels (supervised/guided/autonomous) | Human-in-the-loop for high-risk operations |
| Audit | Event log (existing) | Immutable record of all agent actions |
| Prompt defense | Multi-layer (pattern + semantic + policy) | Protect against injection attacks |

**Short-term (pre-K8s):** Docker-based isolation for agent tool execution. Network restrictions via Docker networking. Autonomy gating already exists.

**Medium-term (K8s):** Agent Sandbox CRD with gVisor. Per-pod NetworkPolicy. Credential injection via K8s Secrets.

**Long-term:** WASM sandboxing for tool-level isolation within agent pods (IronClaw model). E2B integration for code execution tasks.

#### 6. Architecture Evolution Roadmap

```
Current (v0.4)                    Near-term (v0.6-0.8)              Target (v1.0+)
─────────────                     ────────────────────              ──────────────
Single Reflex process             Multi-process                    Kubernetes-native
+ SQLite                          + PostgreSQL                     + Agent Sandbox
+ In-process agents               + Redis task queue               + gVisor isolation
+ No voice                        + LiveKit voice                  + Phaser game viewport
+ No game UI                      + Phaser prototype               + Full simulation
+ Text-only Telegram (BACK-049)   + Telegram notifications         + Multi-channel
                                  + Docker Compose deploy           + Helm chart
                                  + Basic network isolation         + NetworkPolicy + WASM
```

**Priority order for next work items:**

1. **BACK-049: Telegram adapter** (supplementary channel, low risk, immediate user value)
2. **LiveKit voice integration** (core differentiator, replaces current basic voice)
3. **PostgreSQL migration** (K8s prerequisite, also improves single-node reliability)
4. **Phaser viewport prototype** (game-like UI, the visual "wow factor")
5. **Docker Compose multi-process** (agent workers as separate processes)
6. **Helm chart + K8s deployment** (production-grade deployment)

---

## Sources

### A. Channel Strategy
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [aiogram documentation](https://docs.aiogram.dev/)
- [aiogram PyPI](https://pypi.org/project/aiogram/)
- [Telegram Bot FAQ — Rate Limits](https://core.telegram.org/bots/faq)
- [Telegram Rate Limits Explained](https://hfeu-telegram.com/news/telegram-bot-api-rate-limits-explained-856782827/)
- [Telegram Bot Privacy Policy](https://telegram.org/privacy-tpa)
- [GDPR and Telegram Bots](https://dev.to/imthedeveloper/gdpr-and-telegram-bots-26j6)
- [WhatsApp Chatbot Ban — TechCrunch](https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform/)
- [WhatsApp API Pricing 2026](https://chatarmin.com/en/blog/whats-app-api-pricing)
- [WhatsApp Chatbot Ban — Cognativ](https://www.cognativ.com/blogs/post/whatsapp-chatbot-ban-what-it-means-for-ai-and-users-moving-forward/355)
- [Discord Voice Bot — AssemblyAI](https://www.assemblyai.com/blog/build-a-discord-voice-bot-to-add-chatgpt-to-your-voice-channel)
- [Discord Voice Bot — Gladia](https://www.gladia.io/blog/how-to-build-a-voice-to-text-discord-bot-with-gladia-real-time-transcription-api)
- [Element Call — Self-Hosted Voice](https://element.io/blog/end-to-end-encrypted-voice-and-video-for-self-hosted-community-users/)
- [MatrixRTC — Element Blog](https://element.io/blog/exploring-matrixrtc-real-time-communication-in-rooms/)
- [Signal Docs](https://signal.org/docs/)
- [signalbot PyPI](https://pypi.org/project/signalbot/)
- [Bot Development Guide 2025 — Medium](https://alexasteinbruck.medium.com/bot-development-for-messenger-platforms-whatsapp-telegram-and-signal-2025-guide-50635f49b8c6)

### A3-A4. Own Interface & Voice
- [WebRTC AI Voice Video — GetStream](https://getstream.io/blog/webrtc-ai-voice-video/)
- [OpenAI Realtime API vs WebRTC — Skywork](https://skywork.ai/blog/openai-realtime-api-vs-webrtc-2025-which-to-choose/)
- [Speech-to-Speech APIs — GetStream](https://getstream.io/blog/speech-apis/)
- [Real-Time vs Turn-Based Architecture — Softcery](https://softcery.com/lab/ai-voice-agents-real-time-vs-turn-based-tts-stt-architecture)
- [FastRTC](https://fastrtc.org/)
- [PWA Guide 2025 — Codebrand](https://www.codebrand.us/blog/progressive-web-apps-pwa-guide-2025/)
- [PWA Push Notifications — MobileLoud](https://www.mobiloud.com/blog/pwa-push-notifications)
- [Flutter vs React Native vs PWA](https://dev.to/sajan_kumarsingh_b556129/cross-platform-mobile-development-react-native-vs-flutter-vs-progressive-web-apps-in-2025-50am)
- [OpenAI Pricing](https://openai.com/api/pricing/)
- [OpenAI Realtime API Cost Calculator — Skywork](https://skywork.ai/blog/agent/openai-realtime-api-pricing-2025-cost-calculator/)
- [LiveKit Agents — GitHub](https://github.com/livekit/agents)
- [LiveKit Documentation](https://docs.livekit.io/agents/)
- [LiveKit vs Vapi — Modal](https://modal.com/blog/livekit-vs-vapi-article)
- [Pipecat — GitHub](https://github.com/pipecat-ai/pipecat)
- [Pipecat.ai](https://www.pipecat.ai/)
- [Pipecat Review — Neuphonic](https://www.neuphonic.com/blog/pipecat-review-open-source-ai-voice-agents)
- [Vapi Review — Dograh](https://blog.dograh.com/vapi-ai-review-2025-pros-cons-pricing-and-features/)
- [Vapi Alternatives — Synthflow](https://synthflow.ai/blog/vapi-ai-alternatives)

### B. Game-Engine UI
- [Game UI Database — Cities: Skylines](https://www.gameuidatabase.com/gameData.php?id=526)
- [Interface In Game — Cities: Skylines](https://interfaceingame.com/games/cities-skylines/)
- [Stellaris Wiki — UI Overhaul Dynamic](https://stellaris.paradoxwikis.com/UI_Overhaul_Dynamic)
- [Godot Engine](https://godotengine.org/)
- [Godot License (MIT)](https://godotengine.org/license/)
- [Godot GitHub](https://github.com/godotengine/godot)
- [Godot Web Export Docs](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html)
- [Godot Web Export 4.3 Progress](https://godotengine.org/article/progress-report-web-export-in-4-3/)
- [Godot vs Unity 2026 — Ludara](https://ludara.app/blog/godot-vs-unity-2026)
- [Bevy Engine](https://bevy.org/)
- [Bevy WASM — Cheat Book](https://bevy-cheatbook.github.io/platforms/wasm.html)
- [Bevy in 2025 — Medium](https://medium.com/solo-devs/bevy-in-2025-rusts-game-engine-taking-over-indie-dev-caec2ae50c09)
- [Rust Game Engines 2026 Comparison](https://aarambhdevhub.medium.com/rust-game-engines-in-2026-bevy-vs-macroquad-vs-ggez-vs-fyrox-which-one-should-you-actually-use-9bf93669e83f)
- [Unity Runtime Fee Cancellation](https://support.unity.com/hc/en-us/articles/30322080156692)
- [Unity Runtime Fee Scrapped — CG Channel](https://www.cgchannel.com/2024/09/unity-scraps-controversial-runtime-fee-but-raises-prices/)
- [Phaser](https://phaser.io/)
- [Phaser GitHub](https://github.com/phaserjs/phaser)
- [PixiJS](https://pixijs.com/)
- [Phaser vs PixiJS — DEV Community](https://dev.to/ritza/phaser-vs-pixijs-for-making-2d-games-2j8c)
- [Phaser React Template](https://phaser.io/news/2024/02/official-phaser-3-and-react-template)
- [Phaser React Integration Guide](https://arokis.me/articles/react-phaser)
- [JS Game Engines 2025 — LogRocket](https://blog.logrocket.com/best-javascript-html5-game-engines-2025/)

### C. Security
- [IronClaw — GitHub](https://github.com/nearai/ironclaw)
- [OpenClaw Security Analysis — ArXiv](https://arxiv.org/html/2603.10387v1)
- [Securing OpenClaw — Aikido](https://www.aikido.dev/blog/why-trying-to-secure-openclaw-is-ridiculous)
- [OpenClaw/IronClaw/NanoClaw — IBL.ai](https://ibl.ai/blog/openclaw-ironclaw-nanoclaw-securing-autonomous-ai-agents)
- [AI Agent Sandboxing Guide — Northflank](https://northflank.com/blog/how-to-sandbox-ai-agents)
- [gVisor vs Kata vs Firecracker — Northflank](https://northflank.com/blog/kata-containers-vs-firecracker-vs-gvisor)
- [Container Isolation Compared — Edera](https://edera.dev/stories/kata-vs-firecracker-vs-gvisor-isolation-compared)
- [SWE Agent Security Risks — Pillar Security](https://www.pillar.security/blog/the-hidden-security-risks-of-swe-agents-like-openai-codex-and-devin-ai)
- [OpenHands SDK Paper — ArXiv](https://arxiv.org/abs/2511.03690)
- [E2B](https://e2b.dev/)
- [Docker + E2B](https://www.docker.com/blog/docker-e2b-building-the-future-of-trusted-ai/)
- [E2B vs Daytona — Northflank](https://northflank.com/blog/daytona-vs-e2b-ai-code-execution-sandboxes)
- [Top AI Sandbox Platforms 2026 — Koyeb](https://www.koyeb.com/blog/top-sandbox-code-execution-platforms-for-ai-code-execution-2026)
- [Modal Pricing](https://modal.com/pricing)
- [Modal Pricing Guide — Eesel](https://www.eesel.ai/blog/modal-ai-pricing)
- [Fly.io Sprites](https://fly.io/blog/code-and-let-live/)
- [Sprites.dev — Simon Willison](https://simonwillison.net/2026/Jan/9/sprites-dev/)

### D. Kubernetes
- [Agent Sandbox — Google Open Source Blog](https://opensource.googleblog.com/2025/11/unleashing-autonomous-ai-agents-why-kubernetes-needs-a-new-standard-for-agent-execution.html)
- [Agent Sandbox — GitHub](https://github.com/kubernetes-sigs/agent-sandbox)
- [Agent Sandbox — InfoQ](https://www.infoq.com/news/2025/12/agent-sandbox-kubernetes/)
- [Agent Sandbox — Google Cloud Docs](https://docs.google.com/kubernetes-engine/docs/how-to/agent-sandbox)
- [Kagent](https://kagent.dev/)
- [Kagent — CNCF](https://www.cncf.io/projects/kagent/)
- [Agentic AI on GKE — Google Cloud Blog](https://cloud.google.com/blog/products/containers-kubernetes/agentic-ai-on-kubernetes-and-gke)
- [AI on K8s — CNCF Migration Blog](https://www.cncf.io/blog/2026/03/05/the-great-migration-why-every-ai-platform-is-converging-on-kubernetes/)
- [K8s Best Practices 2025 — KodeKloud](https://kodekloud.com/blog/kubernetes-best-practices-2025/)
- [AI/ML K8s Best Practices — Wiz](https://www.wiz.io/academy/ai-security/ai-ml-kubernetes-best-practices)
- [Bitnami PostgreSQL Helm Chart](https://bitnami.com/stack/postgresql/helm)

# Tech Stack Research Summary — DEC-030

**Date:** 2026-03-20
**Decision:** Reflex + PixiJS hybrid (Python backend + WebGL game viewport)
**Status:** Decided — 4 prototypes built, evaluated, compared

---

## 1. Decision: Reflex + PixiJS (Chosen Stack)

**Architecture:**
- **Backend:** Python (Reflex) — all state management, DB, agents, event log, budget
- **Game viewport:** PixiJS WebGL canvas — office floor plan, agent dots, animations
- **Overlay panels:** Reflex Python components — KPIs, activity feed, settings, forms
- **Styling:** CSS with backdrop-blur glass-morphism (Stellaris-inspired)
- **Deployment:** Web (PWA), self-hosted

**Why this was chosen:**
- Keeps existing codebase (789 tests, 15+ Python modules)
- Browser-quality text rendering (HTML/CSS for panels)
- WebGL performance for the game viewport (60fps animations)
- Smallest migration effort — add PixiJS canvas to existing Reflex app
- MIT licensed throughout

---

## 2. Framework Comparison Matrix

| Framework | Language | Web | Desktop | Mobile | Text Quality | Game Viewport | License | Bundle | Migration |
|-----------|----------|-----|---------|--------|-------------|---------------|---------|--------|-----------|
| **Reflex+PixiJS** | **Python+JS** | **WebGL+DOM** | **Electron** | **PWA** | **Best** | **WebGL** | **MIT** | **~250KB** | **None** |
| Reflex (current) | Python | DOM | - | - | Best | SVG only | Apache | ~500KB | None |
| PixiJS+React | JS | WebGL+DOM | Electron | PWA | Best | WebGL | MIT | ~250KB | Rewrite UI |
| Dioxus | Rust | WASM/webview | Webview | Exp. | Good (HTML) | SVG | MIT | ~45KB | Full rewrite |
| egui+eframe | Rust | WASM+WebGL | Native GPU | No | Poor | wgpu | MIT | ~2MB | Full rewrite |
| Flutter | Dart | Canvas | Native GPU | Production | Good (Skia) | CustomPainter | BSD | 2-4MB | Full rewrite |
| Bevy | Rust | WASM | Native | Exp. | Poor (egui) | Full engine | MIT | 12-44MB | Full rewrite |
| Godot | GDScript | WASM+WebGL | Native | Yes | OK | Full engine | MIT | 8-12MB | Full rewrite |
| Unity | C# | WebGL | Native | Yes | Good | Full engine | Proprietary | 2-11MB | Full rewrite |
| Konva | JS | Canvas2D | Electron | - | Best | Canvas2D | MIT | 65KB | Add to Reflex |
| Three.js | JS | WebGL/WebGPU | Electron | - | Best | Overkill (3D) | MIT | 150KB | Add to Reflex |
| Tauri | Rust | Webview | System WV | Yes (v2) | Good (HTML) | SVG | MIT | <5MB | Rewrite |

---

## 3. Rendering Technologies

| Technology | GPU Accel | Text Quality | Use Case |
|-----------|-----------|-------------|----------|
| **DOM/HTML/CSS** | No (composited) | Best (OS text) | Forms, panels, data |
| **Canvas2D** | Partial | Good | Simple 2D diagrams |
| **WebGL** | Yes | Good (bitmap fonts) | Game viewports, animations |
| **WebGPU** | Yes | Good | Next-gen, limited support |
| **wgpu (Rust)** | Yes | Poor (self-rendered) | Native GPU apps |
| **Skia/Impeller** | Yes | Good | Flutter |

---

## 4. Channel Strategy

| Channel | Status | Rationale |
|---------|--------|-----------|
| **Own interface (PWA)** | Primary | Full control, data sovereignty, no rate limits |
| **LiveKit voice** | Planned (BACK-071) | Open-source, self-hostable, real-time STT→LLM→TTS |
| Telegram | Deprioritized | Supplementary only — no real-time voice, privacy concerns |
| WhatsApp | Disqualified | Meta banned general-purpose AI bots (Jan 2026) |
| Discord | Not planned | Wrong audience for enterprise tool |

---

## 5. Security Model (from IronClaw research)

Layered approach:
1. **WASM sandboxing** for tool calls (file system isolation)
2. **Firecracker/E2B** for code execution (microVM isolation)
3. **K8s NetworkPolicy** for network isolation (agent can only reach assigned APIs)
4. **Autonomy gating** as human-in-the-loop control

---

## 6. Kubernetes Path (future)

| Phase | Change | When |
|-------|--------|------|
| Current | Single-process Reflex + SQLite | Now |
| Phase 1 | Add FastAPI endpoints alongside Reflex | BACK-070 |
| Phase 2 | SQLite → PostgreSQL | When multi-user needed |
| Phase 3 | Agent workers as separate K8s pods | When scaling needed |

---

## 7. Mobile Strategy

- **kaits:** PWA (web-first, installable, push notifications)
- **Future mobile-first projects:** Flutter (Dart) or Tauri 2.0 (Rust)

---

## 8. Experiments Conducted

| Prototype | Framework | Key Observation |
|-----------|-----------|-----------------|
| `experiments/dioxus-prototype/` | Dioxus 0.7.3 | SVG viewport works but static; webview on desktop isn't truly native |
| `experiments/egui-prototype/` | egui + eframe | Native GPU, smooth animation, but text rendering noticeably rough |
| `experiments/pixi-prototype/` | PixiJS + React | Best visual quality — WebGL + browser text, Stellaris aesthetic |
| `experiments/reflex-pixi/` | PixiJS in Reflex | Proves the hybrid works — Python overlays + WebGL canvas |

---

## 9. Source Research Documents

- `tech-stack/dioxus-macroquad.md` — Dioxus framework deep dive
- `tech-stack/egui.md` — egui immediate-mode GUI analysis
- `tech-stack/game-engine-options.md` — Browser games, Godot, Bevy, Unity, JS frameworks
- `tech-stack/channel-strategy.md` — Channels, voice, security, Kubernetes
- `../simulation-ui-research.md` — Economy game UI patterns
- `../virtual-office-ui-research.md` — Virtual office floor plan research
- `../agent-feedback-xp-research.md` — Agent benchmarks + feedback→XP

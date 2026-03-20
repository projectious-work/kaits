# Game Engines & Browser Game Technology Research

**Date:** 2026-03-19
**Status:** Research complete
**Context:** Evaluating rendering technologies, game engines, and JS frameworks for kaits' 2D office viewport — a game-like simulation UI embedded in a Python/Reflex web application.

**Related research:**
- `dioxus-macroquad-research.md` — Dioxus + Macroquad deep dive
- `egui-research.md` — egui evaluation
- `simulation-ui-research.md` — UI/UX patterns from business simulation games
- `virtual-office-ui-research.md` — virtual office concepts

---

## 1. How Browser Games Work Technically

### Rendering Technologies

**Canvas2D** — The simplest approach. JavaScript's `CanvasRenderingContext2D` API draws sprites, shapes, text directly. Handles hundreds of draw calls per frame at 60fps on modern hardware. No shader knowledge required. Good for: simple 2D games, prototyping, sprite-based games.

**WebGL (1.0/2.0)** — Hardware-accelerated 2D/3D rendering via the GPU. Uses GLSL shaders for pixel/vertex processing. WebGL 1.0 has 97%+ browser support (2025). WebGL 2.0 adds instanced rendering, 3D textures, MRT. Powers most serious browser games today.

**WebGPU** — Next-generation GPU API, similar to Vulkan/DirectX 12. Ships in Chrome and Safari 17+, behind a flag in Firefox (early 2025). Lower driver overhead than WebGL. Not yet universal enough for production games targeting all users.

**DOM/CSS** — Some simpler games use regular HTML elements with CSS transforms/animations. Limited to simple visual games, card games, text-heavy games. Not suitable for real-time simulation rendering.

### Typical Architecture

Browser games typically use:
1. A **rendering loop** (requestAnimationFrame) at 60fps
2. **Canvas element** (either Canvas2D or WebGL context)
3. **WebSockets** for multiplayer real-time communication
4. **Web Audio API** (or howler.js) for sound
5. **Asset loading** via fetch/XHR for textures, spritesheets, audio

### Real-World Examples

| Game | Technology | Notes |
|------|-----------|-------|
| **agar.io** | Canvas2D + socket.io + Node.js | Simple circles, no WebGL needed |
| **slither.io** | HTML5 Canvas + WebSockets | Canvas2D sufficient for snake-style gameplay |
| **Krunker.io** | Three.js (WebGL) + Node.js + Go | Full 3D FPS; also uses howler.js, tween.js; parts in Rust/WASM |
| **itch.io games** | Mixed: Godot (WASM), Unity (WASM), Phaser, PixiJS, custom | Godot and Unity web exports are common for complex games |
| **diep.io** | Canvas2D + WebSockets | 2D shapes, no textures needed |

### HTML5 Game Landscape 2026

WebAssembly and WebGPU have dramatically expanded what browsers can do. Games compiled from C++, Rust, or GDScript via Emscripten/WASM now run near-native speed. The main constraints are:
- **Initial download size** (WASM runtimes can be 10-30MB)
- **No multithreading** without SharedArrayBuffer (requires COOP/COEP headers)
- **Mobile browser performance** still lags behind desktop

Sources:
- [WebGL Game Engines: High-Performance Browser Games](https://kitemetric.com/blogs/webgl-game-engines-high-performance-browser-games)
- [Game Dev Without An Engine: 2025/2026 Renaissance](https://www.sitepoint.com/game-dev-without-an-engine-the-2025-2026-renaissance/)
- [WebGPU vs WebGL: Why 2026 Browsers Can Render Console-Quality Games](https://cybermaxia.com/en/blog/webgpu-vs-webgl-browser-2026-render-game-konsol)
- [How .io games are built](https://victorzhou.com/blog/build-an-io-game-part-1/)
- [slither.io tech stack (Quora)](https://www.quora.com/What-is-the-tech-stack-used-to-develop-slither-io)
- [Krunker.io history (ioGround)](https://ioground.com/blog/the-history-behind-krunker-io)
- [HTML5 Games in 2026: The Comeback](https://multigamedev.blogspot.com/2025/10/html5-games-2026.html)

---

## 2. Godot for kaits

### Can Godot Be Developed Text-Based (No UI Editor)?

**Partially.** Godot has CLI support:
- `godot --headless` runs without display
- `godot -s script.gd` executes scripts (but scripts must extend SceneTree/MainLoop)
- `godot --export-all` exports from command line
- Scene files (.tscn) and resource files (.tres) are **text-based** and editable by hand/AI
- Project configuration (`project.godot`) is an INI-style text file

**Limitations:**
- The editor is the primary workflow; CLI is secondary
- Command-line web export has had bugs ([GitHub issue #97841](https://github.com/godotengine/godot/issues/97841))
- No language server without the editor running (headless LSP was requested but not implemented)
- Visual node layout, animation timelines, shader graphs all require the editor
- Community tool [gdscript-cli](https://github.com/williamd1k0/gdscript-cli) helps run standalone scripts

**Verdict for AI-assisted dev:** Workable for code (GDScript files), but scene composition and visual design still need the editor. An AI could write GDScript and .tscn files, but would be working blind on layout/visuals.

### GDScript: What Does It Look Like?

GDScript is Python-like with Godot-specific features:

```gdscript
extends CharacterBody2D

@export var speed: float = 200.0
@export var health: int = 100

var direction := Vector2.ZERO

func _ready():
    print("Agent spawned at ", position)

func _process(delta: float):
    direction = Input.get_vector("left", "right", "up", "down")
    velocity = direction * speed
    move_and_slide()

func take_damage(amount: int):
    health -= amount
    if health <= 0:
        queue_free()
```

Key characteristics:
- Indentation-based (like Python)
- Gradually typed (optional type annotations)
- Built-in vector/math types
- Lifecycle methods: `_ready()`, `_process(delta)`, `_physics_process(delta)`
- Signal system for events
- An AI assistant can write GDScript fluently — the syntax is very regular

### Web Export

- Compiles to **WebAssembly** via Emscripten
- Renders via **WebGL 2.0**
- Outputs: `.html`, `.wasm`, `.pck` (game data), `.js` (loader)
- **Single-threaded** export is default and recommended (avoids SharedArrayBuffer issues)
- C# projects **cannot** export to web in Godot 4 — GDScript only
- Can be embedded in an **iframe** on any web page
- The canvas element can be targeted/sized via the HTML template

### Bundle Size

- **Empty project: ~24 MB** (19 MB .wasm + 5 MB .pck and other files)
- With custom export templates (strip unused modules): can reduce to ~10-15 MB
- `wasm-opt -Oz` can further reduce .wasm by 20-30%
- Brotli compression can halve transfer size, but not all hosts support it
- **Minimum realistic size: ~8-12 MB compressed** for a minimal game

### Godot 4.x State (March 2026)

- **Godot 4.4** is current stable
- Mature 2D and 3D rendering
- GDExtension replaces GDNative for native code plugins
- Active development, large community
- MIT licensed

Sources:
- [Godot web export docs](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html)
- [Godot CLI tutorial](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html)
- [Minimizing Godot build size (93MB to 6.4MB)](https://popcar.bearblog.dev/how-to-minify-godots-build-size/)
- [GDScript basics](https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html)
- [GDScript vs Python](https://mcgillij.dev/godot-vs-python.html)
- [gdscript-cli](https://github.com/williamd1k0/gdscript-cli)

---

## 3. Bevy

### Current State (March 2026)

- **v0.18.1** (released 2026-03-04)
- Rapid release cadence: every ~3 months with breaking API changes
- 0.15 (Nov 2024) -> 0.16 (Apr 2025) -> 0.17 (Sep 2025) -> 0.18 (Jan 2026)
- 174 contributors, 659 PRs for 0.18 alone
- MIT + Apache 2.0 dual licensed

### Is It "Too Low Level"?

A simple 2D sprite display in Bevy:

```rust
use bevy::prelude::*;

fn main() {
    App::new()
        .add_plugins(DefaultPlugins)
        .add_systems(Startup, setup)
        .run();
}

fn setup(mut commands: Commands, asset_server: Res<AssetServer>) {
    commands.spawn(Camera2d);
    commands.spawn(Sprite::from_image(asset_server.load("agent.png")));
}
```

This is concise but:
- The ECS (Entity Component System) paradigm is unfamiliar to most developers
- Moving a sprite requires understanding Systems, Queries, Components
- UI layout via `bevy_ui` is basic compared to HTML/CSS
- Breaking API changes every 3 months means constant migration
- **Verdict:** Not "too low level" for rendering, but the ECS paradigm has a learning curve, and the API instability is the real concern

### Web Export (WASM)

- Compiles to WASM targeting WebGL2 (WebGPU web support experimental)
- **Bundle size: 15-44 MB** depending on features
  - With aggressive `opt-level = "z"`, LTO, `wasm-opt`: ~12-15 MB achievable
  - A minimal app can get to ~5-8 MB with careful feature gating
- No multithreading on web
- Performance is limited vs. native
- The `2d` cargo feature can exclude 3D rendering code

### bevy_egui: Best of Both Worlds?

[bevy_egui](https://github.com/vladbat00/bevy_egui) integrates egui panels into a Bevy scene:
- Supports Bevy 0.18 + egui 0.33
- egui panels render as overlays on top of the Bevy scene
- Supports multiple windows, split-screen
- Works on web/WASM (live demo at vladbat00.github.io/bevy_egui/ui)
- Mobile web virtual keyboard support (rough)

**How it works:** egui runs in immediate mode within Bevy's render loop. You define UI panels in system functions, and they overlay the game viewport. The Bevy scene handles the 2D game world; egui handles forms, tables, buttons, text.

**Downsides:**
- egui text rendering is GPU-rasterized, not browser-native (blurry at some scales)
- No CSS styling — egui has its own theming
- No copy/paste from browser, no right-click context menus
- Accessibility is minimal
- Total WASM bundle would be very large (Bevy + egui)

Sources:
- [Bevy 0.18 release](https://bevy.org/news/bevy-0-18/)
- [Bevy WASM cheat book](https://bevy-cheatbook.github.io/platforms/wasm.html)
- [Bevy WASM size optimization](https://bevy-cheatbook.github.io/platforms/wasm/size-opt.html)
- [bevy_egui GitHub](https://github.com/vladbat00/bevy_egui)
- [bevy_egui crates.io](https://crates.io/crates/bevy_egui)

---

## 4. Unity

### WebGL Export Bundle Size

Unity 6 empty web build sizes (from [aras-p benchmark](https://gist.github.com/aras-p/740c2d4f9977ce92b7de72b1394dd365)):

| Configuration | Total Size |
|--------------|-----------|
| Default 3D (URP) | 10.7 MB |
| 2D (Built-in RP) | 7.7 MB |
| Optimized (splash off, packages stripped) | 6.9 MB |
| High code stripping | 4.8 MB |
| Minimal (no Input System, no UI) | 2.3 MB |
| Absolute minimum (LTO) | 2.0 MB |

Practical minimum for a game with UI: **5-8 MB compressed**.

### Headless / Text-Based Development

**Not viable.** Unity fundamentally requires the Unity Editor for:
- Scene composition (YAML .scene files are not human-writable)
- Asset import pipeline (textures, sprites, audio)
- Build configuration
- Prefab management

While Unity has CLI build commands (`Unity -batchmode -buildTarget WebGL`), the development workflow is editor-centric. C# scripts are the most text-editable part, but everything else needs the IDE.

**Verdict for AI-assisted dev:** Poor fit. An AI cannot effectively develop a Unity project without the editor GUI. Scriptable, but scene/asset work is manual.

### Licensing (2026)

- **Runtime fee cancelled** (reversed after 2023 controversy)
- Reverted to seat-based subscriptions with price increases
- Unity Pro: $2,200/year (up 8% from $2,040)
- Unity Enterprise: 25% price increase
- Another 5% increase effective January 2026
- **Unity Personal** remains free (revenue threshold: $200K)
- Trust damage from the controversy persists in the indie community

Sources:
- [Unity 6 empty web build sizes](https://gist.github.com/aras-p/740c2d4f9977ce92b7de72b1394dd365)
- [Unity runtime fee cancellation](https://unity.com/blog/unity-is-canceling-the-runtime-fee)
- [Unity pricing updates](https://unity.com/pricing-updates)
- [Unity 2026 price increases](https://www.cgchannel.com/2025/11/price-of-paid-unity-subscriptions-to-rise-but-free-subs-extended/)

---

## 5. JavaScript 2D Game Frameworks

### PixiJS

- **License:** MIT
- **Current version:** v8.x (8.11.0+)
- **Rendering:** WebGL2 + WebGPU, Canvas2D fallback
- **Bundle size:** ~200-470 KB minified (full); tree-shakeable in v8 to ~100-150 KB for basic 2D
- **React integration:** [@pixi/react](https://github.com/pixijs/pixi-react) — official first-party React bindings. Declarative PixiJS components as React elements. Selective imports via `extend` API.
- **2D capability:** Excellent. Purpose-built for 2D: sprites, tilemaps, particle effects, filters, masking, text
- **Maturity:** Very high. Most popular 2D WebGL renderer. Used in production by Disney, Google, BBC
- **Key strength:** Fastest 2D renderer in JS. Handles thousands of sprites at 60fps
- **Key weakness:** Not a game engine — no physics, no audio, no scene graph. You build game logic yourself or add libraries

Sources:
- [PixiJS v8 launch](https://pixijs.com/blog/pixi-v8-launches)
- [@pixi/react npm](https://www.npmjs.com/package/@pixi/react)
- [PixiJS intro](https://pixijs.com/8.x/guides/getting-started/intro)

### Konva

- **License:** MIT (Konva core); react-konva is MIT
- **Rendering:** Canvas2D (no WebGL)
- **Bundle size:** Konva core ~65 KB min+gzip; react-konva wrapper ~10 KB additional
- **React integration:** [react-konva](https://github.com/konvajs/react-konva) — mature, well-documented. Declarative canvas shapes as React components.
- **2D capability:** Good for structured 2D: shapes, images, text, drag-and-drop, hit detection, layering, events
- **Maturity:** High. 11k+ GitHub stars. Integrations for React, Vue, Svelte, Angular
- **Key strength:** Canvas2D means excellent text rendering (uses native canvas text). Built-in serialization (toJSON/fromJSON). Great for diagram/editor-style UIs
- **Key weakness:** Canvas2D performance ceiling — struggles with thousands of animated sprites. No WebGL acceleration. Better for interactive diagrams than action games

Sources:
- [Konva.js site](https://konvajs.org/)
- [react-konva GitHub](https://github.com/konvajs/react-konva)
- [Konva guide 2025](https://generalistprogrammer.com/tutorials/konva-npm-package-guide)
- [Konva on HN](https://news.ycombinator.com/item?id=43410988)

### Three.js

- **License:** MIT
- **Rendering:** WebGL2 + WebGPU
- **Bundle size:** ~150 KB min+gzip (core); react-three-fiber adds ~30 KB
- **React integration:** [react-three-fiber](https://github.com/pmndrs/react-three-fiber) — excellent. 44% of three.js+React repos use it
- **2D capability:** Possible but overkill. Can do 2D with orthographic camera + sprite planes. [2D RPG example exists](https://dev.to/flagrede/making-a-2d-rpg-game-with-react-tree-fiber-4af1)
- **Maturity:** Very high. The standard for 3D on the web. Massive ecosystem (drei, postprocessing, etc.)
- **Key strength:** If you ever need 3D, this is the answer. Enormous community
- **Key weakness:** 3D-first API makes 2D work feel like a workaround. Higher complexity for simple 2D scenes

Sources:
- [react-three-fiber GitHub](https://github.com/pmndrs/react-three-fiber)
- [2D RPG with R3F](https://dev.to/flagrede/making-a-2d-rpg-game-with-react-tree-fiber-4af1)
- [R3F docs](https://r3f.docs.pmnd.rs/)

### Excalibur.js

- **License:** 2-clause BSD (permissive, commercial OK)
- **Rendering:** WebGL2 via Canvas
- **Bundle size:** ~200 KB min+gzip (estimated)
- **React integration:** None official. Would need manual canvas mounting
- **2D capability:** Full 2D game engine: scenes, actors, physics, input, audio, tilemap, camera, collisions
- **Maturity:** Active development (commits Feb 2026), but still v0.x — API not fully stable
- **Key strength:** TypeScript-native, batteries-included 2D game engine. Feels like a proper game framework
- **Key weakness:** Still pre-1.0. No React integration. Smaller community than PixiJS/Phaser

Sources:
- [Excalibur.js site](https://excaliburjs.com/)
- [Excalibur GitHub](https://github.com/excaliburjs/Excalibur)
- [JS/TS Game Engines 2025](https://gamefromscratch.com/javascript-typescript-game-engines-in-2025/)

### Kaplay (successor to Kaboom.js)

- **License:** MIT
- **Rendering:** WebGL2
- **Bundle size:** ~100-150 KB min+gzip (estimated)
- **React integration:** None. Has its own KAPLAYGROUND web editor
- **2D capability:** Full 2D game library: sprites, scenes, collisions, UI, audio. Fun-first API
- **Maturity:** Active (updates through early 2026). Successor to Kaboom.js, fully compatible with Kaboom 3000
- **Key strength:** Extremely beginner-friendly API. Fast prototyping. 90+ built-in examples
- **Key weakness:** No React integration. Opinionated API may conflict with embedding in a larger app. Smaller ecosystem

Sources:
- [KAPLAY site](https://kaplayjs.com/)
- [KAPLAY GitHub](https://github.com/kaplayjs/kaplay)

### Cocos Creator (now COCOS 4)

- **License:** **MIT** (as of January 2026 — fully open-sourced, all commercial clauses removed)
- **Rendering:** WebGL2, native renderers
- **Bundle size:** JS runtime optimized for web; smaller packages than WASM-based engines
- **React integration:** None. Has its own editor (PinK IDE)
- **2D capability:** Full 2D + 3D engine. Strong in mobile/web game development, especially in Asia
- **Maturity:** Very high. Used for countless mobile games. Major player in China
- **Key strength:** Now MIT licensed. Cross-platform (web, iOS, Android, mini-games). Optimized JS web runtime
- **Key weakness:** Editor-dependent workflow (PinK IDE). Not embeddable in React. Asia-centric documentation/community

Sources:
- [COCOS 4 open source announcement](https://www.prnewswire.com/news-releases/cocos-4-is-here-fully-open-source-302652264.html)
- [COCOS 4 goes open source (It's FOSS)](https://itsfoss.com/news/cocos-4-game-engine/)

### PlayCanvas

- **License:** MIT (engine); Editor also MIT (open-sourced July 2025)
- **Rendering:** WebGL2 + WebGPU + WebXR
- **Bundle size:** Engine core ~300-500 KB min+gzip (estimated from npm package)
- **React integration:** **Yes!** [React integration launched Jan 2025](https://blog.playcanvas.com/) — thin wrapper for declarative 3D/2D construction in React
- **2D capability:** Primarily 3D-focused, but supports 2D via sprite components
- **Maturity:** High. Used by Snap, ARM, and others for web 3D. Active development
- **Key strength:** Web-native from the start. React integration. Both engine and editor are MIT. WebGPU support
- **Key weakness:** 3D-first design. 2D is second-class. Complex for simple 2D scenes

Sources:
- [PlayCanvas engine GitHub](https://github.com/playcanvas/engine)
- [PlayCanvas React integration](https://blog.playcanvas.com/)
- [PlayCanvas editor open-sourced](https://alternativeto.net/news/2025/8/playcanvas-editor-frontend-is-now-open-source-with-mit-license/)

### Babylon.js

- **License:** Apache 2.0
- **Rendering:** WebGL2 + WebGPU (since v5.0, May 2022)
- **Bundle size:** ~650 KB min+gzip (core optimized); full package 3+ MB
- **React integration:** Community wrappers exist, no official React bindings
- **2D capability:** 3D engine. 2D via GUI module or sprite manager — not its strength
- **Maturity:** Very high. v8.2 (Apr 2025). Microsoft-backed. Huge feature set
- **Key strength:** Best WebGPU support in JS. Professional 3D rendering. Excellent docs (Playground)
- **Key weakness:** Apache 2.0 (not MIT, but still permissive). 3D-focused. Heavy for 2D use cases

Sources:
- [Babylon.js WebGPU docs](https://doc.babylonjs.com/setup/support/webGPU)
- [Babylon.js Wikipedia](https://en.wikipedia.org/wiki/Babylon.js)
- [Babylon.js v8.0 release](https://forum.babylonjs.com/t/current-state-of-webgpu-support-in-babylon-js/57134)

---

## 6. Integration with Reflex (Python Web Framework)

### How Reflex Works

Reflex compiles Python to a **React/Next.js frontend** + **FastAPI backend**. UI is defined in Python, compiled to React components. All state management runs server-side in Python. The frontend is a standard Next.js app.

### Wrapping React Components in Reflex

Reflex has first-class support for [wrapping React npm packages](https://reflex.dev/docs/wrapping-react/overview/):

```python
import reflex as rx

class PixiViewport(rx.NoSSRComponent):
    """Wrap @pixi/react for game canvas."""
    library = "@pixi/react"
    tag = "Stage"
    lib_dependencies: list[str] = ["pixi.js"]

    width: rx.Var[int] = 800
    height: rx.Var[int] = 600
```

**Key mechanisms:**
1. **`rx.Component`** — wraps a React component, specifying `library` (npm package) and `tag` (component name)
2. **`rx.NoSSRComponent`** — same but disables server-side rendering (needed for canvas/WebGL components)
3. **`lib_dependencies`** — additional npm packages to install
4. **`rx.el`** — raw HTML elements (div, canvas, etc.)
5. **Custom JavaScript hooks** via `add_hooks()` for imperative JS code

### Embedding a Canvas Library in Reflex

**Approach A: Wrap @pixi/react as a Reflex component**
- Create a Python class wrapping `<Stage>` from @pixi/react
- PixiJS sprites/containers become child components
- State flows from Python (Reflex state) -> React props -> PixiJS scene
- Effort: Medium. Need to wrap each PixiJS component type. ~100-200 lines of Python wrappers
- Proven pattern: similar to how `reflex-spline` wraps Spline 3D scenes

**Approach B: Wrap react-konva**
- Same pattern: wrap `<Stage>`, `<Layer>`, `<Rect>`, `<Image>`, `<Text>` etc.
- Konva's simpler API means fewer wrapper classes needed
- Canvas2D text rendering = crisp text in the viewport

**Approach C: Raw HTML canvas + custom JS**
- Use `rx.el.canvas()` to place a canvas element
- Use `add_custom_code()` / `add_hooks()` to inject JS that initializes PixiJS/Konva on that canvas
- More control, less Reflex integration (events need manual bridging)

### Has Anyone Done Game-Like Rendering in Reflex?

No documented cases of game engines in Reflex. However:
- `reflex-spline` wraps Spline 3D scenes (similar complexity to a 2D game canvas)
- `reflex-webcam` wraps a video/canvas component
- The wrapping pattern is well-established and documented

### Effort Estimate

| Approach | Effort | Integration Quality |
|----------|--------|-------------------|
| Wrap @pixi/react | 2-3 days | High — declarative, props flow from Python |
| Wrap react-konva | 1-2 days | High — simpler API, fewer components |
| Raw canvas + JS hooks | 1-2 days | Medium — manual event bridging |
| Godot iframe embed | 0.5 days | Low — separate app, no state integration |

Sources:
- [Reflex wrapping React overview](https://reflex.dev/docs/wrapping-react/overview/)
- [Reflex custom components](https://reflex.dev/docs/custom-components/overview/)
- [Reflex wrapping examples](https://reflex.dev/docs/wrapping-react/more-wrapping-examples/)
- [Reflex architecture](https://reflex.dev/blog/2024-03-21-reflex-architecture/)

---

## 7. Rendering Targets Comparison

| Engine/Framework | Web (WASM) | Web (JS/Canvas) | Desktop | Mobile | Text-based dev | License | Bundle size (web) | React integration |
|-----------------|-----------|----------------|---------|--------|---------------|---------|------------------|------------------|
| **Godot 4** | Yes (Emscripten) | No | Yes | Yes | Partial (CLI + text files) | MIT | ~12-24 MB | No (iframe only) |
| **Bevy 0.18** | Yes (wasm32) | No | Yes | Experimental | Yes (pure Rust code) | MIT/Apache 2.0 | ~12-44 MB | No |
| **Unity 6** | Yes (IL2CPP) | No | Yes | Yes | No (editor required) | Proprietary (free tier) | ~2-11 MB | No |
| **PixiJS 8** | N/A | Yes (WebGL2/WebGPU) | Via Electron | Via webview | Yes (pure JS/TS) | MIT | ~100-470 KB | Yes (@pixi/react) |
| **Konva** | N/A | Yes (Canvas2D) | Via Electron | Via webview | Yes (pure JS/TS) | MIT | ~65 KB core | Yes (react-konva) |
| **Three.js** | N/A | Yes (WebGL2/WebGPU) | Via Electron | Via webview | Yes (pure JS/TS) | MIT | ~150 KB core | Yes (R3F) |
| **Excalibur** | N/A | Yes (WebGL2) | Via Electron | Via webview | Yes (pure TS) | BSD 2-clause | ~200 KB | No |
| **Kaplay** | N/A | Yes (WebGL2) | Via Electron | Via webview | Yes (pure JS/TS) | MIT | ~100-150 KB | No |
| **PlayCanvas** | N/A | Yes (WebGL2/WebGPU) | Via Electron | Via webview | Partial (editor helps) | MIT | ~300-500 KB | Yes (Jan 2025) |
| **Babylon.js** | N/A | Yes (WebGL2/WebGPU) | Via Electron | Via webview | Yes (pure JS/TS) | Apache 2.0 | ~650 KB core | Community |
| **Cocos 4** | N/A | Yes (WebGL2) | Yes | Yes (native) | No (editor required) | MIT | ~200-400 KB (JS runtime) | No |
| **egui** | Yes (wasm32) | No | Yes | Limited | Yes (pure Rust) | MIT/Apache 2.0 | ~2-5 MB | No |
| **Dioxus 0.7** | Yes (wasm32 DOM) | Yes (web-sys) | Yes (WebView) | Yes | Yes (pure Rust) | MIT/Apache 2.0 | ~45-60 KB | N/A (is a React alternative) |

---

## 8. Recommendation for kaits

### Requirements Recap

- Python backend (FastAPI/Reflex) — existing stack, want to keep
- 2D office viewport — agents moving around a floor plan, game-like feel
- Professional overlay panels — forms, tables, KPIs, task detail panels
- Text quality matters — readable labels, agent names, metrics
- MIT license preferred
- AI-assisted development — Claude writes the code
- Current stack: Reflex (Python -> Next.js)

### Options Analysis

#### (a) Reflex + PixiJS canvas (keep Python stack, add JS game layer)

**How it works:** Wrap `@pixi/react` as Reflex components. The office viewport is a PixiJS `<Stage>` canvas embedded in the Reflex page. Agent positions, floor plan tiles, and animations render via PixiJS. All surrounding UI (panels, forms, tables, nav) stays in Reflex Python components.

**Pros:**
- Keep 100% of existing Python/Reflex codebase
- PixiJS is the fastest 2D web renderer (~100-200 KB addition)
- @pixi/react is first-party, well-maintained
- Reflex custom component wrapping is well-documented
- Agent positions flow: Python state -> Reflex -> React props -> PixiJS sprites
- Professional panels stay in Reflex (HTML/CSS text, full accessibility)
- AI can write both Python (Reflex) and JS/TS (PixiJS) code effectively
- MIT licensed

**Cons:**
- Two languages (Python + JS/TS) for the frontend
- PixiJS is a renderer, not a game engine — need to build viewport logic (pan, zoom, click-to-select)
- WebGL text in PixiJS canvas is bitmap-rendered (less crisp than HTML text at fractional scales)

**Effort:** ~2-3 days for basic viewport integration; ~1-2 weeks for a polished office scene

#### (b) Reflex + Konva canvas

**How it works:** Same as (a) but with react-konva instead of @pixi/react.

**Pros:**
- Same stack benefits as (a)
- Canvas2D text is **native browser text rendering** — crisp at any scale
- Simpler API than PixiJS — shapes, images, text, events, drag-and-drop built in
- Smaller bundle (~65 KB)
- Better for diagram/editor-style interactions (which office floor plans resemble)
- Serialization built in (toJSON)

**Cons:**
- Canvas2D performance ceiling — may struggle with 100+ animated agents
- No WebGL acceleration — no particle effects, no shaders
- Less "game-like" feel — more diagram-tool, less simulation

**Effort:** ~1-2 days for basic viewport; ~1 week for polished office scene

#### (c) Dioxus frontend (Rust, web-quality text, SVG viewport)

See `dioxus-macroquad-research.md` for deep analysis. Summary:
- Replaces Reflex entirely with a Rust frontend
- SVG viewport for the office floor plan
- Excellent text rendering (browser-native DOM)
- Requires rewriting all UI in Rust
- v0.7 is pre-1.0, API still changing

**Effort:** 2-4 weeks to rebuild current Reflex UI in Dioxus

#### (d) Godot web export + Python backend

**How it works:** Develop the game viewport in Godot/GDScript. Export to web. Embed in an iframe on the Reflex page. Python backend communicates via WebSocket.

**Pros:**
- Full game engine capabilities (physics, animation, particles, tilemap)
- GDScript is Python-like — familiar syntax
- Mature 2D engine with visual editor

**Cons:**
- **12-24 MB additional download** for the Godot WASM runtime
- iframe isolation — poor integration with surrounding Reflex UI
- State synchronization between Python backend and Godot is complex
- Editor-dependent workflow hurts AI-assisted development
- Two completely separate applications to maintain

**Effort:** ~1 week for basic office scene in Godot; integration pain is ongoing

#### (e) Bevy + bevy_egui (Rust game engine + UI panels)

**How it works:** Replace entire frontend with Bevy (WASM). Use bevy_egui for overlay panels.

**Pros:**
- True game engine with ECS, physics, rendering pipeline
- egui panels provide forms, tables, buttons
- Pure Rust — AI can write it

**Cons:**
- **12-44 MB WASM bundle**
- egui text is GPU-rasterized — blurry at some scales
- No browser-native UI features (copy/paste, right-click, accessibility)
- Breaking API changes every 3 months
- Replaces entire Reflex stack
- egui is not production-grade for professional enterprise UI

**Effort:** 3-6 weeks to rebuild all UI in Bevy + egui

### Recommendation

**Primary recommendation: (a) Reflex + PixiJS** or **(b) Reflex + Konva**

The choice between PixiJS and Konva depends on the office viewport's visual complexity:

| Factor | PixiJS | Konva |
|--------|--------|-------|
| Performance (many sprites) | Excellent (WebGL) | Good (Canvas2D) |
| Text quality in canvas | Bitmap (good, not perfect) | Native (excellent) |
| Game-like effects | Yes (particles, filters, shaders) | Limited |
| Drag-and-drop | Manual | Built-in |
| Bundle size | ~100-200 KB | ~65 KB |
| React bindings | @pixi/react (official) | react-konva (mature) |
| Learning curve | Medium | Low |
| Serialization | Manual | Built-in (toJSON) |

**For kaits specifically, Konva is the better starting choice because:**

1. **Text quality** — Agent names, status labels, KPI numbers in the viewport need to be crisp. Konva's Canvas2D uses native text rendering.
2. **Interaction model** — The office viewport is closer to an interactive diagram (click agents, drag rooms, hover for info) than an action game. Konva excels at this.
3. **Complexity** — kaits needs maybe 20-50 agents on screen, not thousands. Canvas2D performance is more than adequate.
4. **Overlay panels stay in Reflex** — All the professional UI (task forms, tables, sidebars) remains in Python with full HTML/CSS quality. The canvas is just the viewport.
5. **Effort** — react-konva has fewer concepts to wrap than @pixi/react.

**If visual effects become important later** (particle trails, shader-based lighting, hundreds of animated entities), upgrading the viewport from Konva to PixiJS is straightforward — the Reflex integration pattern is identical, and the surrounding UI is unaffected.

### Recommended Architecture

```
┌─────────────────────────────────────────┐
│           Reflex Page (Python)          │
│                                         │
│  ┌──────────────┐  ┌────────────────┐  │
│  │  Nav / Header │  │  Task Detail   │  │
│  │  (Reflex)     │  │  Panel (Reflex)│  │
│  ├──────────────┤  │                │  │
│  │              │  │  • Status form │  │
│  │  Office      │  │  • Event log   │  │
│  │  Viewport    │  │  • KPI charts  │  │
│  │  (Konva      │  │  • Actions     │  │
│  │   Canvas)    │  │                │  │
│  │              │  └────────────────┘  │
│  │  • Floor plan│                      │
│  │  • Agent     │  ┌────────────────┐  │
│  │    sprites   │  │  Agent List    │  │
│  │  • Labels    │  │  (Reflex)      │  │
│  │  • Click     │  └────────────────┘  │
│  │    events    │                      │
│  └──────────────┘                      │
│                                         │
│  Python State (agent positions, tasks)  │
│         ↕ WebSocket (Reflex)            │
│  FastAPI Backend (kaits core)           │
└─────────────────────────────────────────┘
```

### Implementation Path

1. **Day 1:** Create Reflex wrapper for react-konva (`Stage`, `Layer`, `Rect`, `Image`, `Text`, `Group`)
2. **Day 2:** Build static office floor plan (rooms, desks, labels)
3. **Day 3:** Add agent sprites with position state, click-to-select
4. **Day 4:** Connect to kaits backend state (agent positions, statuses)
5. **Day 5:** Polish — hover tooltips, status colors, simple animations

**Fallback:** If Konva proves too limited for visual ambitions, swap to PixiJS using the same Reflex wrapper pattern. The Python-side code changes minimally.

---

## Appendix: Key Source URLs

### General Browser Games
- https://kitemetric.com/blogs/webgl-game-engines-high-performance-browser-games
- https://www.sitepoint.com/game-dev-without-an-engine-the-2025-2026-renaissance/
- https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API
- https://aklic.com/how-browser-games-are-built-the-complete-2025-guide/

### Godot
- https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html
- https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html
- https://popcar.bearblog.dev/how-to-minify-godots-build-size/

### Bevy
- https://bevy.org/news/bevy-0-18/
- https://bevy-cheatbook.github.io/platforms/wasm.html
- https://bevy-cheatbook.github.io/platforms/wasm/size-opt.html
- https://github.com/vladbat00/bevy_egui

### Unity
- https://gist.github.com/aras-p/740c2d4f9977ce92b7de72b1394dd365
- https://unity.com/blog/unity-is-canceling-the-runtime-fee
- https://unity.com/pricing-updates

### JS Frameworks
- https://pixijs.com/blog/pixi-v8-launches
- https://github.com/pixijs/pixi-react
- https://konvajs.org/
- https://github.com/konvajs/react-konva
- https://github.com/pmndrs/react-three-fiber
- https://excaliburjs.com/
- https://kaplayjs.com/
- https://github.com/playcanvas/engine
- https://doc.babylonjs.com/setup/support/webGPU
- https://www.prnewswire.com/news-releases/cocos-4-is-here-fully-open-source-302652264.html

### Reflex Integration
- https://reflex.dev/docs/wrapping-react/overview/
- https://reflex.dev/docs/custom-components/overview/
- https://reflex.dev/blog/2024-03-21-reflex-architecture/

### Rust Alternatives
- https://github.com/DioxusLabs/dioxus
- https://github.com/emilk/egui

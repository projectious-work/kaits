# Dioxus & Macroquad Research for kaits Game-Like UI

**Date:** 2026-03-19
**Status:** Research complete
**Context:** Evaluating Rust-based UI frameworks for building a Cities:Skylines-style overlay UI for the AI agent orchestrator (office floor plan viewport + overlay panels).

---

## 1. Dioxus Overview

### Current Version

- **v0.7.3** (released 2026-01-17), CLI `dioxus-cli` v0.7.3
- 35.4k GitHub stars
- Crate: `dioxus = { version = "0.7" }`
- Sources: [GitHub](https://github.com/DioxusLabs/dioxus), [crates.io](https://crates.io/crates/dioxus), [docs.rs](https://docs.rs/dioxus)

### Supported Targets

| Target | Renderer | Notes |
|--------|----------|-------|
| Web (WASM) | web-sys DOM | Compiles to WASM, ~45-60KB min bundle |
| Desktop | WebView or experimental WGPU | Windows, macOS, Linux; <5MB binary |
| Mobile | Native via JNI/Obj-C | iOS, Android |
| SSR / Fullstack | Axum integration | Server-side render + hydration |
| LiveView | WebSocket streaming | Server renders, streams to client |

### Component Model (RSX Macro)

Dioxus uses an RSX macro -- a Rust-native JSX analog. Components are plain functions returning `Element`:

```rust
use dioxus::prelude::*;

fn main() {
    dioxus::launch(App);
}

#[component]
fn App() -> Element {
    let mut count = use_signal(|| 0);
    rsx! {
        h1 { "High-Five counter: {count}" }
        button { onclick: move |_| count += 1, "Up high!" }
    }
}
```

State management combines ideas from React (hooks/signals), Solid (fine-grained reactivity), and Svelte. Hooks include `use_signal`, `use_memo`, `use_effect`, `use_future`, `use_resource`.

### Routing

Enum-based typesafe routing (not file-based). Requires feature flag:

```toml
[dependencies]
dioxus = { version = "0.7", features = ["router"] }
```

```rust
#[derive(Clone, Debug, PartialEq, Routable)]
enum Route {
    #[route("/")]
    Home,
    #[route("/about")]
    About,
    #[route("/user/:id")]
    User { id: u32 },
}

fn main() {
    dioxus::launch(|| rsx! { Router::<Route> {} });
}
```

Navigation via `Link { to: Route::About, "Go to About" }`.

### Styling: Tailwind CSS

Dioxus 0.7 has **automatic Tailwind support** -- `dx` detects `tailwind.css` at project root and runs the Tailwind CLI automatically.

Manual setup:

1. Create `input.css` at project root:
   ```css
   @import "tailwindcss";
   @source "./src/**/*.{rs,html,css}";
   ```
2. Reference in component:
   ```rust
   rsx! {
       document::Stylesheet { href: asset!("/assets/tailwind.css") }
       div { class: "bg-slate-900 text-white p-4", "Hello" }
   }
   ```
3. Dev: `npx @tailwindcss/cli -i ./input.css -o ./assets/tailwind.css --watch`
4. Or just run `dx serve` -- it auto-compiles Tailwind.

Dioxus also supports **scoped CSS** (per-component styles) natively in 0.7.

### Fullstack / SSR Setup

```toml
[dependencies]
dioxus = { version = "0.7", features = ["fullstack"] }

[features]
default = ["web"]
web = ["dioxus/web"]
server = ["dioxus/server"]
```

- `dx serve --web` builds two binaries: client WASM + server (Axum)
- Server functions are type-safe Axum endpoints callable from client
- Use `#[cfg(feature = "server")]` / `#[cfg(feature = "web")]` to gate platform-specific code

### WebSocket Support (First-Party)

Dioxus 0.7 includes built-in WebSocket hooks integrated with Axum:

**Server side:**
```rust
#[get("/api/uppercase_ws")]
async fn uppercase_ws(options: WebSocketOptions) -> Result<Websocket> {
    Ok(options.on_upgrade(move |mut socket| async move {
        _ = socket.send("Hello!".to_string()).await;
        while let Ok(msg) = socket.recv().await {
            _ = socket.send(msg.to_ascii_uppercase()).await;
        }
    }))
}
```

**Typed messages (JSON or CBOR):**
```rust
#[derive(Serialize, Deserialize)]
enum ClientEvent { TextInput(String) }

#[derive(Serialize, Deserialize)]
enum ServerEvent { Uppercase(String) }

#[get("/api/ws")]
async fn ws(options: WebSocketOptions) -> Result<Websocket<ClientEvent, ServerEvent>> { ... }
```

**Client side:**
```rust
let mut socket = use_websocket(|| uppercase_ws(WebSocketOptions::new()));

use_future(move || async move {
    while let Ok(msg) = socket.recv().await {
        messages.push(msg);
    }
});

rsx! {
    input {
        oninput: move |e| async move {
            _ = socket.send(ClientEvent::TextInput(e.value())).await;
        },
    }
}
```

Key features: bidirectional typed messaging, `.status()` for connection state, automatic deser on `.recv()`, custom headers/protocols, reconnection strategies.

### Hot Reload

"Subsecond" hot-patching: edit Rust code and see changes without losing app state. Works across Web (WASM), Desktop, and Mobile. This is a major DX advantage.

### Project Setup (`dx new`)

```bash
cargo install dioxus-cli
dx new my_project
# Prompts: template (bare-bones/jumpstart/workspace), fullstack, routing, Tailwind, platform
cd my_project
dx serve
# -> http://127.0.0.1:8080
```

Generated structure:
```
my_project/
  Cargo.toml
  Cargo.lock
  Dioxus.toml
  assets/
    favicon.ico
    main.css
  src/
    main.rs
```

---

## 2. Macroquad Overview

### Current Version

- **v0.4.14** (as of 2026-02)
- Crate: `macroquad = "0.4"`
- Sources: [GitHub](https://github.com/not-fl3/macroquad), [macroquad.rs](https://macroquad.rs/), [docs.rs](https://docs.rs/macroquad)

### What It Is

Macroquad is a simple immediate-mode 2D/3D game library for Rust, inspired by raylib. Key traits:
- Efficient 2D rendering with automatic geometry batching
- Built-in immediate mode UI (megaui)
- Minimal dependencies, fast compile (~16s clean build)
- Async main loop (`#[macroquad::main("Title")] async fn main()`)

### WASM Support

First-class. Compile with:
```bash
cargo build --target wasm32-unknown-unknown --release
```
Output: `target/wasm32-unknown-unknown/release/game.wasm`

Requires a small JS+HTML loader. Supports WebGL1 (including iOS Safari).

### Can Macroquad Coexist with Dioxus?

**No, not practically.** They have competing architectural needs:

1. **Main loop conflict**: Macroquad takes over the main loop with `#[macroquad::main]` async fn. Dioxus also needs to own the main loop/scheduler.
2. **Rendering conflict**: Macroquad renders to a Canvas/WebGL context. Dioxus renders to the DOM. They would need separate rendering targets in the same page.
3. **WASM toolchain**: Macroquad uses raw `wasm32-unknown-unknown` + custom JS glue. Dioxus uses `wasm-bindgen` + `web-sys`. These have historically had compatibility issues.

**Verdict:** Do not combine them. Instead, use Dioxus with inline SVG or Canvas API for the viewport rendering (see section 3).

---

## 3. For kaits: Cities:Skylines Overlay UI Pattern

### Architecture: Full-Screen Viewport + Overlay Panels

The target UX is a game-like interface with:
- A **full-screen viewport** showing the office floor plan (the "world")
- **Overlay panels** (HUD) for agent status, task queues, notifications
- Panels are semi-transparent, docked to edges or floating

### Rendering the Office Floor Plan

**Recommended approach: Inline SVG in Dioxus.**

Dioxus natively supports the SVG namespace in RSX. You can render an interactive floor plan as an SVG element:

```rust
rsx! {
    svg {
        view_box: "0 0 1200 800",
        width: "100%",
        height: "100%",
        class: "absolute inset-0",

        // Floor plan background
        rect { x: "0", y: "0", width: "1200", height: "800", fill: "#1a1a2e" }

        // Room
        rect { x: "100", y: "100", width: "200", height: "150",
               fill: "#16213e", stroke: "#0f3460", stroke_width: "2" }

        // Agent avatar (dynamic position from state)
        circle { cx: "{agent.x}", cy: "{agent.y}", r: "12",
                 fill: "#e94560", class: "cursor-pointer",
                 onclick: move |_| select_agent(agent.id) }

        // Agent label
        text { x: "{agent.x}", y: "{agent.y - 18}",
               text_anchor: "middle", fill: "white", font_size: "10",
               "{agent.name}" }
    }
}
```

**Why SVG over Canvas:**
- Dioxus can diff SVG elements through its virtual DOM -- automatic updates when state changes
- SVG elements are individually clickable/hoverable (no hit-testing needed)
- Tailwind/CSS animations work on SVG elements
- No need for `requestAnimationFrame` loops or Canvas API interop
- Sufficient performance for ~50-100 agents on a floor plan (not a 60fps game)

**Alternative: Canvas via web-sys (escape hatch)**
- Use `web_sys::HtmlCanvasElement` + `CanvasRenderingContext2d` for pixel-level control
- Requires manual `requestAnimationFrame` loop and `use_effect` integration
- Only needed if SVG performance is insufficient (unlikely for this use case)

### Overlay Panel Layout with Tailwind

```rust
rsx! {
    // Full-screen container
    div { class: "relative w-screen h-screen bg-gray-950 overflow-hidden",

        // SVG Viewport (floor plan) -- fills entire screen
        FloorPlanViewport { agents: agents.read().clone() }

        // Top bar overlay
        div { class: "absolute top-0 left-0 right-0 h-12 bg-black/60 backdrop-blur-sm
                       flex items-center px-4 text-white z-10",
            "kaits -- Virtual Office"
        }

        // Left panel: Agent list
        div { class: "absolute top-14 left-0 w-72 bottom-0 bg-gray-900/80
                       backdrop-blur-md border-r border-gray-700 overflow-y-auto z-10",
            AgentListPanel {}
        }

        // Right panel: Task detail
        div { class: "absolute top-14 right-0 w-96 bottom-0 bg-gray-900/80
                       backdrop-blur-md border-l border-gray-700 overflow-y-auto z-10",
            TaskDetailPanel {}
        }

        // Bottom bar: Event log
        div { class: "absolute bottom-0 left-72 right-96 h-48 bg-gray-900/80
                       backdrop-blur-md border-t border-gray-700 z-10",
            EventLogPanel {}
        }
    }
}
```

### WebSocket to Python Backend

For kaits, the Dioxus frontend connects to the existing Python backend via WebSocket:

**Option A: Dioxus WASM client-only (recommended for kaits)**
- Build Dioxus as a **standalone WASM SPA** (no Dioxus server/SSR)
- Use `gloo-net` or `web-sys` WebSocket to connect to the Python FastAPI/WebSocket backend
- Serve the compiled WASM + HTML from Python (or static hosting)

```toml
[dependencies]
dioxus = { version = "0.7", features = ["web", "router"] }
gloo-net = "0.6"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
```

```rust
use gloo_net::websocket::{futures::WebSocket, Message};

let ws = WebSocket::open("ws://localhost:8000/ws").unwrap();
let (mut write, mut read) = ws.split();

// Send
write.send(Message::Text(serde_json::to_string(&cmd)?)).await?;

// Receive
while let Some(Ok(Message::Text(msg))) = read.next().await {
    let event: ServerEvent = serde_json::from_str(&msg)?;
    // update state
}
```

**Option B: Use Dioxus built-in `use_websocket`**
- Requires Dioxus fullstack mode with an Axum server
- The Axum server would proxy to or replace the Python backend
- More complex migration path but gains type-safety

**Recommendation:** Option A. Keep the Python backend, build Dioxus as a WASM SPA, communicate via WebSocket with JSON messages. This is the lowest-risk migration path.

---

## 4. Minimal Setup: Hello World with Routing + Tailwind + WebSocket

### Cargo.toml

```toml
[package]
name = "kaits-ui"
version = "0.1.0"
edition = "2021"

[dependencies]
dioxus = { version = "0.7", features = ["web", "router"] }
gloo-net = "0.6"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
futures = "0.3"
```

### src/main.rs

```rust
use dioxus::prelude::*;

#[derive(Clone, Debug, PartialEq, Routable)]
enum Route {
    #[route("/")]
    Dashboard,
    #[route("/agents")]
    Agents,
    #[route("/tasks")]
    Tasks,
}

fn main() {
    dioxus::launch(|| rsx! { Router::<Route> {} });
}

#[component]
fn Dashboard() -> Element {
    rsx! {
        document::Stylesheet { href: asset!("/assets/tailwind.css") }
        div { class: "relative w-screen h-screen bg-gray-950 text-white",
            // SVG viewport
            svg { class: "absolute inset-0 w-full h-full",
                view_box: "0 0 1200 800",
                rect { x: "0", y: "0", width: "1200", height: "800", fill: "#0f172a" }
                text { x: "600", y: "400", text_anchor: "middle", fill: "#94a3b8",
                       font_size: "24", "Virtual Office Floor Plan" }
            }
            // Overlay panel
            div { class: "absolute top-4 right-4 w-80 bg-gray-900/80 backdrop-blur rounded-lg p-4",
                h2 { class: "text-lg font-bold mb-2", "Agent Status" }
                p { class: "text-gray-400", "3 agents active" }
            }
        }
    }
}

#[component]
fn Agents() -> Element {
    rsx! { div { "Agents page" } }
}

#[component]
fn Tasks() -> Element {
    rsx! { div { "Tasks page" } }
}
```

### input.css (Tailwind entry point)

```css
@import "tailwindcss";
@source "./src/**/*.{rs,html,css}";
```

### Build & Run

```bash
cargo install dioxus-cli
dx serve          # dev server at http://127.0.0.1:8080
dx build --web    # production WASM build
```

---

## 5. Comparison: Dioxus vs Reflex (Current kaits Stack)

| Dimension | Reflex (Python, current) | Dioxus (Rust) |
|-----------|-------------------------|---------------|
| **Language** | Python (pure) | Rust |
| **Architecture** | Server-rendered React via WebSocket; all state on server | Client-side WASM SPA or fullstack SSR |
| **Bundle size** | ~500KB+ JS (React runtime) + server round-trips | ~45-60KB WASM (no React) |
| **Latency** | Every interaction round-trips to Python server | Client-side state; WS only for data sync |
| **Performance** | Bound by Python GIL + WebSocket latency | Native WASM speed; virtual DOM diffing |
| **Build time** | Instant (Python) | ~30-60s initial; <1s hot-reload with Subsecond |
| **DX** | Write Python, get web app | Write Rust, get web/desktop/mobile app |
| **Learning curve** | Low (Python devs) | High (Rust ownership, lifetimes, RSX macro) |
| **Ecosystem** | 20k+ GitHub stars; growing component library | 35k+ GitHub stars; smaller component ecosystem |
| **Styling** | Chakra UI / Tailwind via props | Tailwind CSS (first-class), scoped CSS |
| **Routing** | Page-based Python decorators | Enum-based typesafe router |
| **WebSocket** | Built-in (Reflex's core transport) | Built-in (`use_websocket`) or `gloo-net` |
| **Desktop/Mobile** | Web only | Web, Desktop, Mobile from same codebase |
| **Game-like UI** | Possible but awkward (React abstractions) | Natural (SVG in RSX, Canvas access, CSS animations) |
| **Production maturity** | Pre-1.0 (0.8.x); APIs change between versions | Pre-1.0 (0.7.x); APIs change between versions |
| **Hot reload** | Fast refresh (Python) | Subsecond hot-patching (Rust) |

### Key Trade-offs for kaits

**Arguments for Dioxus:**
- Game-like UI with SVG floor plans is natural in Dioxus RSX
- Client-side rendering eliminates round-trip latency for UI interactions
- ~10x smaller bundle (45KB vs 500KB+)
- Desktop app option for free (same codebase)
- Rust type safety catches UI bugs at compile time
- WebSocket to Python backend is straightforward

**Arguments for staying with Reflex:**
- Existing codebase: ~621 tests, 9+ features implemented
- Team knows Python; Rust has steep learning curve
- Reflex handles server state naturally (kaits is server-heavy)
- No build step for UI iteration
- Component library (Chakra UI) covers common patterns

**Hybrid option:**
- Keep Python backend (FastAPI + WebSocket)
- Build a new Dioxus WASM frontend that connects via WebSocket
- Incremental: start with the floor plan viewport as a Dioxus component embedded in an iframe, expand over time
- Risk: maintaining two frontends during transition

---

## 6. Verdict & Recommendations

### For the Game-Like Viewport Specifically

Dioxus is the stronger choice. The Cities:Skylines overlay pattern (SVG viewport + Tailwind overlay panels) maps directly to Dioxus's capabilities. Inline SVG in RSX with signal-based reactivity gives smooth, low-latency agent visualization without needing a game engine.

### Macroquad Is Not Needed

Macroquad solves a different problem (60fps game rendering with sprites, physics). The kaits virtual office is a **data visualization** problem, not a game rendering problem. SVG in Dioxus handles it well. If 3D or high-framerate rendering is ever needed, look at Bevy + `dioxus-in-bevy` (experimental).

### Migration Strategy

1. **Phase 1:** Build Dioxus WASM SPA as a standalone `kaits-ui` crate. WebSocket to existing Python backend. Deploy as static files served by FastAPI.
2. **Phase 2:** Replace Reflex pages incrementally -- dashboard first, then task management.
3. **Phase 3:** Optionally migrate server functions to Axum for end-to-end Rust type safety.

### Risk Assessment

| Risk | Mitigation |
|------|------------|
| Rust learning curve for team | Start with viewport only; keep Python backend |
| Dioxus pre-1.0 API instability | Pin to 0.7.x; expect migration for 1.0 |
| SVG performance with many agents | Benchmark at 100+ agents; fall back to Canvas if needed |
| Two-frontend maintenance burden | Time-box Phase 1 to validate before committing |

---

## Sources

- [Dioxus Official Site](https://dioxuslabs.com/)
- [Dioxus GitHub (35.4k stars)](https://github.com/DioxusLabs/dioxus)
- [Dioxus Releases (v0.7.3)](https://github.com/dioxuslabs/dioxus/releases)
- [Dioxus 0.7 Routing Guide](https://dioxuslabs.com/learn/0.7/essentials/router/)
- [Dioxus 0.7 Tailwind Guide](https://dioxuslabs.com/learn/0.7/guides/utilities/tailwind/)
- [Dioxus 0.7 Fullstack Guide](https://dioxuslabs.com/learn/0.7/essentials/fullstack/)
- [Dioxus 0.7 WebSocket Guide](https://dioxuslabs.com/learn/0.7/essentials/fullstack/websockets/)
- [Dioxus 0.7 Project Setup](https://dioxuslabs.com/learn/0.7/tutorial/new_app/)
- [Dioxus Fullstack Project Setup](https://dioxuslabs.com/learn/0.7/essentials/fullstack/project_setup/)
- [Dioxus Canvas Discussion](https://github.com/DioxusLabs/dioxus/discussions/999)
- [Dioxus SVG Issue #2274](https://github.com/DioxusLabs/dioxus/issues/2274)
- [Dioxus Charts (SVG-based)](https://github.com/dioxus-community/dioxus-charts)
- [dioxus-websocket-hooks](https://crates.io/crates/dioxus-websocket-hooks)
- [dioxus-in-bevy (experimental)](https://github.com/carlosdp/dioxus-in-bevy)
- [Macroquad GitHub](https://github.com/not-fl3/macroquad)
- [Macroquad Docs (v0.4.14)](https://docs.rs/macroquad/latest/macroquad/)
- [Macroquad WASM Guide](https://mq.agical.se/release-web.html)
- [Leptos vs Yew vs Dioxus Comparison 2026](https://reintech.io/blog/leptos-vs-yew-vs-dioxus-rust-frontend-framework-comparison-2026)
- [Rust Game Engines 2026 (Bevy vs Macroquad)](https://aarambhdevhub.medium.com/rust-game-engines-in-2026-bevy-vs-macroquad-vs-ggez-vs-fyrox-which-one-should-you-actually-use-9bf93669e83f)
- [Fullstack Rust with Dioxus (2026-03)](https://dasroot.net/posts/2026/03/fullstack-rust-dioxus-web-apps/)
- [Reflex Architecture](https://reflex.dev/blog/2024-03-21-reflex-architecture/)
- [Reflex GitHub](https://github.com/reflex-dev/reflex)

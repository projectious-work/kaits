# egui Research for kaits AI Agent Orchestrator UI

**Date:** 2026-03-19
**Status:** Research complete
**Context:** Evaluating egui (Rust immediate-mode GUI) as the UI framework for kaits — an AI agent orchestrator with RPG-style gamification and company simulation. The UI vision is a Cities:Skylines-style overlay (office floor plan 2D viewport + dashboard panels around it).

---

## 1. Project Health & Stability

### Key Metrics

| Metric | Value | Source |
|--------|-------|--------|
| GitHub stars | ~28.4k | [GitHub](https://github.com/emilk/egui) |
| All-time crates.io downloads | 13.8M+ | [crates.io](https://crates.io/crates/egui) |
| Published versions | 58 | crates.io |
| Latest version | 0.33.3 (Dec 2024) | [Releases](https://github.com/emilk/egui/releases) |
| License | MIT / Apache 2.0 (dual) | GitHub |
| Rendering backends | glow (OpenGL), wgpu (Vulkan/Metal/DX12/WebGPU) | [docs.rs](https://docs.rs/eframe/latest/eframe/) |

### Maintainer: Emil Ernerfeldt (@emilk)

- Creator of egui, co-founder & CTO of [Rerun.io](https://rerun.io)
- 20+ years coding experience, gaming industry background
- Focus on blazing-fast developer tools
- Sources: [GitHub profile](https://github.com/emilk/emilk), [Rerun team](https://rerun.io/team)

### Funding Model

egui development is **sponsored by Rerun**, which raised:
- **$3.37M seed** (June 2022)
- **$17M seed extension** (March 2025) led by Point Nine, with angel investors including Guillermo Rauch (Vercel CEO), Wes McKinney (pandas/Arrow creator)
- **Total: $20.2M** raised to date
- Rerun uses egui as its core UI framework (Rerun Viewer), so continued egui investment is commercially motivated
- Sources: [TechCrunch](https://techcrunch.com/2025/03/20/reruns-open-source-ai-platform-for-robots-drones-and-cars-revs-up-with-17m-seed/), [SiliconANGLE](https://siliconangle.com/2025/03/20/rerun-gets-17m-build-essential-data-infrastructure-ai-powered-robots-drones-cars/)

### API Stability & Breaking Changes

**egui is pre-1.0 and each minor version has breaking changes.** From the README:

> "egui is in heavy development, with each new version having breaking changes."

Recent breaking changes (sampled from changelog):
- **0.33.0** (Oct 2024): Plugin system, improved kerning, iOS safe area support
- **0.32.0** (Jul 2024): `StrokeKind` parameter required for rectangle painting, `Rounding` renamed to `CornerRadius`, pixel-perfect SVG rendering, `Atom` type for mixing text+images
- **0.31.0** (Feb 2024): `Frame` now includes stroke width in padding, `Scene` container added, smaller integer types for `CornerRadius`/`Margin`/`Shadow`
- **0.30.0** (Dec 2023): `egui_kittest` testing framework, `Modal` widget

**Release cadence:** Roughly every 2-4 months. Breaking changes are well-documented in CHANGELOG.md with warning symbols.

**Assessment:** API churn is real but manageable — changes are mostly renames and signature additions, not architectural rewrites. Pin your version and budget migration time per upgrade.

Source: [CHANGELOG.md](https://github.com/emilk/egui/blob/main/CHANGELOG.md), [Releases](https://github.com/emilk/egui/releases)

---

## 2. Platform Targets

### Desktop (Primary Target)

| OS | Backend | Status |
|----|---------|--------|
| Windows | eframe + wgpu (DX12/Vulkan) or glow (OpenGL) | Stable, production-ready |
| macOS | eframe + wgpu (Metal) or glow | Stable |
| Linux (X11) | eframe + wgpu (Vulkan) or glow | Stable |
| Linux (Wayland) | eframe + wgpu | Some reported issues with input events ([#3924](https://github.com/emilk/egui/issues/3924)); glow works fine |

**Backend choice:**
- **glow** — lightweight, fewer dependencies, faster compilation, good enough for 2D UIs
- **wgpu** — required for custom GPU rendering (our game viewport), supports modern graphics APIs, community converging on it as Rust's standard graphics layer

For kaits: **wgpu is the right choice** because we need custom 2D rendering for the office floor plan viewport alongside egui panels.

### Web / WASM

- eframe compiles to WASM and renders to a `<canvas>` element via WebGL/WebGPU
- **No DOM at all** — everything is GPU-rendered on a canvas
- The same Rust code runs on both native and web with zero platform-specific code
- Web demo: [egui.rs](https://www.egui.rs/)
- Limitation: no access to browser DOM APIs, no CSS, no native `<input>` elements

### Mobile

| Platform | Status | Notes |
|----------|--------|-------|
| Android | Experimental, works via eframe | Community-reported success; eframe "mostly just works" |
| iOS | Experimental | Safe area support added in 0.33.0; community demos via egui-miniquad |

Mobile is **not production-ready** but possible via WASM-in-WebView or native eframe builds.

### Embedded

No first-class support. Some community projects use egui with custom backends on embedded Linux (e.g., Raspberry Pi).

### Cross-Platform Appearance

egui renders identically on all platforms — it does NOT use native OS widgets. The look is consistent but not platform-native. This is a feature for games/tools but a limitation for "native-feeling" apps.

Sources: [eframe docs](https://docs.rs/eframe/latest/eframe/), [LogRocket blog](https://blog.logrocket.com/building-cross-platform-gui-apps-rust-using-egui/)

---

## 3. Visual Quality & Theming

### Default Appearance

egui's default look is **clean, functional, and distinctly "tool-like"** — similar to Dear ImGui but more polished. It does not look like a native OS app. Think: game engine editor, developer tools, data dashboards.

**Live demo:** [https://www.egui.rs/](https://www.egui.rs/) — try it in the browser.

The Rerun Viewer ([rerun.io](https://rerun.io)) demonstrates that egui can produce professional, polished UIs when properly themed. Rerun publishes `re_ui` as their custom egui design system crate.

### Theming System

egui's styling is comprehensive and hierarchical:

**Three-level cascade:**
1. **Global** — `Context::set_style()` for all viewports
2. **Per-UI** — `Ui::style_mut()` with copy-on-write semantics
3. **Per-Widget** — `Button::fill(Color32::RED)`, `Label::text_color()`

**Customizable properties:**
- Colors: background, text, widget fills, strokes, shadows, selection highlights (all per interaction state: inactive, hovered, active, disabled)
- Spacing: item spacing, window margins, button padding, indentation, scroll bar dimensions
- Rounding: per-corner radius on all containers
- Fonts: custom TTF/OTF loading, font families (Proportional, Monospace), text styles (Body, Heading, Button, Small, Monospace), custom text styles
- Animation timing: configurable `animation_time` for hover transitions, panel expansion

**Built-in themes:** `Visuals::dark()` and `Visuals::light()` with one-line toggle via `global_dark_light_mode_switch`. System theme detection via `ThemePreference`.

Source: [Style docs](https://docs.rs/egui/latest/egui/style/struct.Style.html), [Visuals docs](https://docs.rs/egui/latest/egui/style/struct.Visuals.html), [DeepWiki](https://deepwiki.com/emilk/egui/5.1-styling-and-theming)

### High-DPI / Retina

egui handles DPI scaling automatically via the windowing backend (winit). Fonts are rendered at the correct DPI. SVG rendering uses `available_size` as a hint for rasterization quality.

**Known issue:** SVG caching can cause blurriness when the same SVG is rendered at different sizes — workaround is `ctx.forget_image()` between renders ([#3501](https://github.com/emilk/egui/issues/3501)).

### Custom Rendering

- **Images:** Supported via `egui_extras` image loaders (PNG, JPEG, GIF, WebP, SVG)
- **SVG:** Pixel-perfect since 0.32.0; loaded as images
- **Arbitrary shapes:** `Painter` API for lines, circles, rectangles, Bezier curves, meshes
- **Custom shaders:** Via wgpu `PaintCallback` (see Section 6)

### Text Rendering

Uses its own software text rasterizer (not system text rendering). Font kerning improved in 0.33.0. Anti-aliasing is handled by the GPU. Quality is good but not at native OS level (no subpixel rendering, no hinting). Acceptable for tool/game UIs.

### Assessment for kaits

The default look is **more than acceptable** for our use case (game-like dashboard, not a consumer app). With custom theming we can achieve a polished "control room" aesthetic. The Rerun Viewer proves this is possible.

---

## 4. Component Library

### Built-in Widgets (egui core)

| Category | Widgets |
|----------|---------|
| Buttons | `Button`, `ImageButton`, `RadioButton`, `Checkbox` |
| Text | `Label`, `Hyperlink`, `Link`, `RichText` |
| Input | `TextEdit` (single/multiline), `DragValue`, `Slider` |
| Selection | `ComboBox`, `SelectableLabel` |
| Display | `ProgressBar`, `Spinner`, `Separator`, `Image` |
| Color | `color_picker` module |
| Layout | `Window`, `SidePanel`, `TopBottomPanel`, `CentralPanel`, `ScrollArea`, `Grid`, `CollapsingHeader`, `Group`, `Scene` (pannable/zoomable) |
| Popups | `Modal`, tooltips, context menus |

Source: [egui::widgets](https://docs.rs/egui/latest/egui/widgets/index.html)

### egui_extras

Adds features that require larger dependencies:
- **`TableBuilder`** — scrollable table with resizable columns, striped rows, heterogeneous row heights
- **Date picker**
- **Image loaders** (PNG, JPEG, GIF, WebP, SVG via `all_loaders` feature)
- **Syntax highlighting** (via `syntect`)

**Table limitations:** No built-in sorting. You implement sorting in your data model and rebuild the table. Third-party `egui_tabular` and `egui-data-table` add sorting, column reordering, and undo/redo.

Source: [egui_extras docs](https://docs.rs/egui_extras), [TableBuilder](https://docs.rs/egui_extras/latest/egui_extras/struct.TableBuilder.html)

### egui_plot (now part of egui_extras or separate crate)

Line charts, bar charts, scatter plots, legends, axis labels. Adequate for dashboard KPIs but not a full charting library.

### Notable Third-Party Widgets

| Crate | Purpose | Source |
|-------|---------|--------|
| `egui_dock` | Tabs and docking (VS Code-style) | [GitHub](https://github.com/Adanos020/egui_dock) |
| `egui_tiles` | Tiling layout with drag-and-drop, resizing (by Rerun) | [GitHub](https://github.com/rerun-io/egui_tiles) |
| `egui_node_graph` | Node-graph editor (visual programming) | [GitHub](https://github.com/setzer22/egui_node_graph) |
| `egui_notify` / `egui-toast` | Toast/notification popups | [#1942](https://github.com/emilk/egui/issues/1942) |
| `egui_commonmark` | Markdown rendering | [#1942](https://github.com/emilk/egui/issues/1942) |
| `egui-file-dialog` | Native-style file picker | [#1942](https://github.com/emilk/egui/issues/1942) |
| `egui_dnd` | Drag-and-drop | [#1942](https://github.com/emilk/egui/issues/1942) |
| `egui_cable` | Cable/wire connections between ports | [#1942](https://github.com/emilk/egui/issues/1942) |
| `egui-gizmo` | 3D transformation gizmo | [#1942](https://github.com/emilk/egui/issues/1942) |

Full list: [Third-party egui libraries wiki](https://github.com/emilk/egui/issues/1942)

### What's Missing for a Dashboard/Settings UI?

- **No built-in rich data grid** with sorting/filtering/editing (need third-party)
- **No tree view** widget (need to build from `CollapsingHeader`)
- **No tab bar** without third-party (use `egui_dock` or `egui_tiles`)
- **No form validation** framework (roll your own)
- **No i18n/l10n** built-in
- **No native file dialogs** (use `rfd` crate or `egui-file-dialog`)

---

## 5. Building Custom Components

### How Immediate Mode Works

Every frame (~60fps), your code **describes the entire UI from scratch**. There is no persistent widget tree, no callbacks, no message passing. State lives in your Rust structs.

```rust
// This runs every frame:
fn ui_counter(ui: &mut egui::Ui, counter: &mut i32) {
    ui.horizontal(|ui| {
        if ui.button("−").clicked() {
            *counter -= 1;
        }
        ui.label(counter.to_string());
        if ui.button("+").clicked() {
            *counter += 1;
        }
    });
}
```

**Key insight:** No separation between "building" and "updating" the UI. Button creation and click handling happen in the same expression. This eliminates entire categories of bugs (stale callbacks, forgotten state synchronization).

### Example: KPI Card

```rust
fn kpi_card(ui: &mut egui::Ui, title: &str, value: &str, trend: f32) {
    egui::Frame::none()
        .fill(Color32::from_rgb(30, 30, 40))
        .rounding(8.0)
        .inner_margin(12.0)
        .show(ui, |ui| {
            ui.label(RichText::new(title).small().color(Color32::GRAY));
            ui.label(RichText::new(value).heading().strong());
            let color = if trend >= 0.0 { Color32::GREEN } else { Color32::RED };
            ui.label(RichText::new(format!("{:+.1}%", trend)).color(color));
        });
}
```

### Layout System

egui uses a **linear layout** model (not flexbox):
- `ui.horizontal()` — left to right
- `ui.vertical()` — top to bottom
- `egui::Grid` — column-aligned rows
- `ui.columns(n, ...)` — equal-width columns
- `ui.allocate_space()` — manual positioning
- Nesting: any container can contain any other

**Not flexbox:** No `flex-grow`, no percentage widths, no CSS-like responsive breakpoints. You size things explicitly or let them auto-size to content. This is simpler but less flexible than CSS.

### Scrolling, Drag-and-Drop, Tooltips, Modals

- **Scrolling:** `ScrollArea::vertical().show(ui, |ui| { ... })` — works with virtualized content
- **Drag-and-drop:** Built-in via `dnd_drag_source` / `dnd_drop_target` with payload system; `egui_dnd` for richer support
- **Tooltips:** `.on_hover_text("...")` on any response, or `.on_hover_ui(|ui| { ... })` for rich tooltips
- **Modals:** `Modal::new()` blocks input to background; custom popups via `Area::new().show()`

### Animation

egui provides:
- `ctx.animate_bool()` — smooth 0.0→1.0 transitions
- `ctx.animate_value_with_time()` — arbitrary value interpolation
- Configurable `animation_time` in `Style`
- For pulsing/custom effects: use frame time delta and manual interpolation

**No declarative animation system** (no CSS transitions equivalent). You compute animated values yourself each frame.

### Assessment for kaits

Building custom widgets like status badges, KPI cards, and agent cards is straightforward — typically 10-30 lines of Rust per widget. The immediate-mode pattern makes it easy to show/hide elements based on state. The lack of flexbox means dashboard layouts require more explicit sizing than CSS.

---

## 6. Integration with wgpu (Game Viewport)

### Paint Callback System

egui's wgpu integration allows **custom GPU rendering within egui panels** — exactly what kaits needs for the office floor plan viewport.

**Architecture:**
1. Implement `egui_wgpu::CallbackTrait` with three methods:
   - `prepare()` — called before egui render pass; start your own render pass, upload data
   - `finish_prepare()` — called after all callbacks prepare
   - `paint()` — called during egui's render pass; issue draw commands into the shared `wgpu::RenderPass`
2. Store GPU resources in `CallbackResources` type map
3. Attach callback via `Callback::new_paint_callback(rect, your_callback)`

**Example:** The official `custom3d_wgpu` demo renders a spinning 3D triangle inside an egui panel: [custom3d_wgpu.rs](https://github.com/emilk/egui/blob/main/crates/egui_demo_app/src/apps/custom3d_wgpu.rs)

### Scene Container (0.31.0+)

`egui::Scene` provides a **pannable, zoomable canvas** that can contain egui widgets and child UIs. Designed for graph editors and map-like interfaces. This could be used for the office floor plan if we render furniture/agents as egui widgets rather than custom GPU sprites.

### Performance

| Scenario | Expected FPS | Notes |
|----------|-------------|-------|
| Static dashboard, ~50 widgets | 60+ FPS | egui only repaints on interaction; near-zero CPU when idle |
| Dashboard + 2D viewport (sprites, floor plan) | 60 FPS | Custom wgpu rendering decoupled from egui layout cost |
| Scrollable table, 8000+ rows | 60 FPS | With virtualized scrolling |
| Debug build | 60 FPS | Explicitly targeted by the project |

egui typically takes **1-2ms per frame** for layout+rendering. A developer reported **1500 FPS** with glow backend for a scrollable grid. Another built a profiler UI handling 8192 nodes at smooth FPS.

**Idle efficiency:** egui only repaints when there is interaction or an active animation. No CPU waste when the app is sitting idle.

Sources: [PaintCallback docs](https://docs.rs/egui/latest/egui/struct.PaintCallback.html), [egui_wgpu docs](https://docs.rs/egui-wgpu), [custom3d_wgpu](https://github.com/emilk/egui/blob/main/crates/egui_demo_app/src/apps/custom3d_wgpu.rs)

---

## 7. Effort Assessment

### Lines of Code: Form Example

A form with 5 text inputs, 2 dropdowns, and a save button:

```rust
fn settings_form(ui: &mut egui::Ui, state: &mut Settings) {
    egui::Grid::new("settings_grid").num_columns(2).show(ui, |ui| {
        ui.label("Name:");
        ui.text_edit_singleline(&mut state.name);
        ui.end_row();

        ui.label("Email:");
        ui.text_edit_singleline(&mut state.email);
        ui.end_row();

        ui.label("API Key:");
        ui.text_edit_singleline(&mut state.api_key);
        ui.end_row();

        ui.label("Host:");
        ui.text_edit_singleline(&mut state.host);
        ui.end_row();

        ui.label("Port:");
        ui.text_edit_singleline(&mut state.port);
        ui.end_row();

        ui.label("Provider:");
        egui::ComboBox::from_id_salt("provider")
            .selected_text(&state.provider)
            .show_ui(ui, |ui| {
                ui.selectable_value(&mut state.provider, "OpenAI".into(), "OpenAI");
                ui.selectable_value(&mut state.provider, "Anthropic".into(), "Anthropic");
            });
        ui.end_row();

        ui.label("Model:");
        egui::ComboBox::from_id_salt("model")
            .selected_text(&state.model)
            .show_ui(ui, |ui| {
                ui.selectable_value(&mut state.model, "gpt-4".into(), "gpt-4");
                ui.selectable_value(&mut state.model, "claude-3".into(), "claude-3");
            });
        ui.end_row();
    });

    if ui.button("Save").clicked() {
        // save logic
    }
}
```

**~35 lines of Rust** for a complete, functional form. The equivalent HTML/CSS/JS would be similar in line count but spread across 3 files (markup, styles, handlers).

### Lines of Code: Data Table with Sorting

Using `egui_extras::TableBuilder`:

```rust
fn task_table(ui: &mut egui::Ui, tasks: &mut Vec<Task>, sort_col: &mut usize, ascending: &mut bool) {
    TableBuilder::new(ui)
        .striped(true)
        .resizable(true)
        .column(Column::auto().at_least(100.0))  // Name
        .column(Column::auto().at_least(80.0))   // Status
        .column(Column::auto().at_least(80.0))   // Priority
        .header(20.0, |mut header| {
            for (i, name) in ["Name", "Status", "Priority"].iter().enumerate() {
                header.col(|ui| {
                    if ui.button(*name).clicked() {
                        if *sort_col == i { *ascending = !*ascending; }
                        else { *sort_col = i; *ascending = true; }
                    }
                });
            }
        })
        .body(|body| {
            body.rows(20.0, tasks.len(), |mut row| {
                let task = &tasks[row.index()];
                row.col(|ui| { ui.label(&task.name); });
                row.col(|ui| { ui.label(&task.status); });
                row.col(|ui| { ui.label(&task.priority); });
            });
        });
}
```

**~25 lines** for a sortable, resizable, striped table. Sorting logic is your own (~5 additional lines to sort the Vec). Comparable to a React table component.

### Compared to HTML/CSS

| Aspect | egui | HTML/CSS/JS |
|--------|------|-------------|
| Form (5 inputs, 2 selects, button) | ~35 lines Rust | ~30 lines HTML + ~20 CSS + ~15 JS |
| Table with sorting | ~25 lines Rust | ~40 lines HTML/JS + ~30 CSS (or use a library) |
| Custom card widget | ~15 lines Rust | ~10 HTML + ~20 CSS |
| State management | Mutable references (zero boilerplate) | useState/signals/store + callbacks |
| File count | 1 .rs file | 3+ files (HTML, CSS, JS) or framework-specific |

**Key tradeoff:** egui has less visual customizability than CSS but dramatically less boilerplate for interactive behavior.

### Learning Curve

For someone who knows React/HTML/CSS:
- **Immediate mode is unfamiliar** but conceptually simpler (no lifecycle, no virtual DOM diff, no hooks rules)
- **Rust ownership** is the real learning curve, not egui itself
- egui's API is well-documented and consistent
- **1-2 days** to build basic UIs; **1-2 weeks** to be productive with custom widgets and layouts

### AI Coding Assistant (Claude) Compatibility

egui is well-represented in Rust training data. Claude can:
- Generate correct egui widget code from descriptions
- Navigate the `Style`/`Visuals` API for theming
- Implement `PaintCallback` for custom rendering
- Write `egui_extras` table code

The API is simple enough that even when Claude gets details wrong, fixes are trivial (it's just function calls, not complex type-level programming).

---

## 8. Comparison with Alternatives

### egui vs Iced

| Dimension | egui | Iced |
|-----------|------|------|
| Paradigm | Immediate mode (describe UI every frame) | Retained mode, Elm architecture (Model-Update-View) |
| State management | Mutable references, zero boilerplate | Messages + update function |
| Learning curve | Lower (just call functions) | Moderate (learn Elm pattern) |
| Visual quality | Consistent tool look; good with theming | Custom rendered; can look polished |
| Accessibility | Windows Narrator works | Accessibility issue open for 4+ years |
| WASM/Web | Yes (canvas-based) | Yes (canvas-based) |
| Custom GPU rendering | Excellent (PaintCallback + wgpu) | Possible but less documented |
| Sponsor | Rerun ($20M funded) | System76 (COSMIC desktop) |
| Maturity | More releases, larger ecosystem | Slower release cadence |

**Verdict for kaits:** egui wins on custom GPU integration, ecosystem size, and simplicity. Iced's Elm architecture adds unnecessary ceremony for a game-like UI.

### egui vs Slint

| Dimension | egui | Slint |
|-----------|------|-------|
| Paradigm | Code-only (Rust) | Declarative DSL (`.slint` files) + Rust/C++/JS bindings |
| Visual quality | Tool-like default | More polished, design-first |
| Developer tooling | Basic (egui_kittest) | Excellent (live preview, VS Code extension, design tool) |
| License | MIT/Apache 2.0 | GPL/commercial dual license |
| Custom GPU rendering | Excellent | Limited (no paint callback equivalent) |
| Learning curve | Just Rust | Learn `.slint` DSL + Rust interop |
| Accessibility | Good (Narrator works) | Good |

**Verdict for kaits:** Slint's GPL license is problematic. Its design-first approach is great for traditional apps but its lack of custom GPU rendering support makes it unsuitable for our game viewport requirement.

### egui vs Dioxus

| Dimension | egui | Dioxus |
|-----------|------|--------|
| Paradigm | Immediate mode, no markup | RSX macro (JSX-like), React-style |
| Rendering | Custom GPU (glow/wgpu) | WebView (WebView2/WebKitGTK) on desktop |
| Visual quality | Tool-like | Full CSS styling (looks like a web app) |
| Bundle size | 5-15 MB native | <5 MB native |
| Platform targets | Desktop, Web, Android (experimental), iOS (experimental) | Desktop, Web, Mobile, SSR, LiveView |
| Custom GPU rendering | Native support | Not possible (WebView sandbox) |
| CSS/HTML | None (Rust-only) | Full CSS support |
| Performance | Direct GPU, 1-2ms frames | WebView overhead, DOM diffing |
| Stars | ~28k | ~35k |

**Verdict for kaits:** Dioxus is disqualified by its WebView-based desktop rendering — we cannot embed a custom wgpu 2D viewport inside a WebView. Dioxus plans to move to WGPU (Blitz) in the future but this is not available yet.

### Summary Matrix

| Requirement | egui | Iced | Slint | Dioxus |
|-------------|------|------|-------|--------|
| Custom 2D game viewport | **Excellent** | Possible | Poor | Impossible |
| Dashboard panels | Good | Good | Good | Excellent |
| Theming/styling | Good | Good | Excellent | Excellent (CSS) |
| Cross-platform (desktop) | Excellent | Good | Good | Good |
| Web/WASM | Good | Good | Limited | Excellent |
| Ecosystem/widgets | Large | Medium | Small | Medium |
| License | MIT | MIT | GPL/Commercial | MIT |
| AI-codeable | High | Medium | Medium | High |

Sources: [2025 Survey](https://www.boringcactus.com/2025/04/13/2025-survey-of-rust-gui-libraries.html), [AN4T comparison](https://an4t.com/rust-gui-libraries-compared/), [Performance comparison](http://lukaskalbertodt.github.io/2023/02/03/tauri-iced-egui-performance-comparison.html)

---

## 9. Notable Projects Built with egui

### Production Applications

| Project | Description | Link |
|---------|-------------|------|
| **Rerun Viewer** | Multimodal data visualization for robotics/CV (egui's flagship showcase) | [rerun.io](https://rerun.io) |
| **prof-viewer** | Profiler UI running at 200-400 FPS, WASM demo available | [HN thread](https://news.ycombinator.com/item?id=35723038) |
| **egui_demo_app** | Official demo showing all widgets, theming, 3D rendering | [egui.rs](https://www.egui.rs/) |

### Game Engine Integration

- **Bevy + bevy_egui** — most popular Rust game engine uses egui for debug UIs, editor tools, in-game settings
- **Custom engines** — egui is commonly used for in-game parameter tweaking and debug overlays

### Community Showcase

The egui Discord server and [GitHub Discussion #974](https://github.com/emilk/egui/discussions/974) contain dozens of community projects including:
- IDE for a game engine (built on Bevy + egui)
- Data dashboards and monitoring tools
- Audio/music production tools
- Scientific visualization

### Assessment

egui is proven in production for **developer tools and visualization dashboards** — exactly the kaits use case. Rerun demonstrates that a well-funded team can build professional-grade UIs with egui.

---

## 10. Conclusions & Recommendation for kaits

### Why egui is the Right Choice

1. **Custom wgpu viewport:** The `PaintCallback` system lets us render the office floor plan with custom wgpu shaders inside an egui panel — the core architectural requirement
2. **Dashboard panels:** SidePanel, TopBottomPanel, CentralPanel map directly to our Cities:Skylines-style overlay layout
3. **Scene container:** Pannable/zoomable canvas for the floor plan view
4. **Simplicity:** Immediate mode means no framework ceremony, no message bus, no virtual DOM — just Rust functions
5. **Performance:** 60 FPS with 50+ widgets and a custom viewport is well within reach; idle efficiency means no CPU waste
6. **Funded maintainer:** Rerun's $20M backing means egui development will continue
7. **AI-friendly:** Claude can generate correct egui code quickly

### Known Limitations to Mitigate

| Limitation | Mitigation |
|------------|------------|
| Pre-1.0 API churn | Pin version, budget migration time per upgrade |
| No native OS look | Acceptable for game-like UI; custom theme |
| No flexbox layout | Use explicit sizing; `egui_tiles` for complex layouts |
| No built-in table sorting | Implement in data model (trivial) |
| SVG caching bugs | Use `forget_image()` workaround |
| No IME support | Not critical for English-primary tool UI |
| Mobile is experimental | Desktop + Web are our primary targets |

### Architecture Sketch for kaits

```
┌─────────────────────────────────────────────┐
│ TopBottomPanel: Menu bar, KPI summary       │
├──────────┬──────────────────┬───────────────┤
│ SidePanel│  CentralPanel    │ SidePanel     │
│ (left):  │  ┌────────────┐  │ (right):      │
│ Agent    │  │ wgpu Scene │  │ Agent detail  │
│ list,    │  │ Office     │  │ Task panel    │
│ nav tree │  │ floor plan │  │ Event log     │
│          │  │ (custom    │  │               │
│          │  │  rendering)│  │               │
│          │  └────────────┘  │               │
├──────────┴──────────────────┴───────────────┤
│ BottomPanel: Event timeline, notifications  │
└─────────────────────────────────────────────┘
```

The CentralPanel uses `PaintCallback` to render the 2D office floor plan with wgpu. All surrounding panels are standard egui widgets. The `Scene` container enables pan/zoom on the floor plan.

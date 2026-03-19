# Experiments

UI framework prototypes for kaits — comparing approaches for the game-like company simulation interface.

## Prototypes

| Directory | Framework | Targets | Status |
|-----------|-----------|---------|--------|
| `dioxus-prototype/` | Dioxus 0.7.3 (Rust → WASM/webview) | Web, Desktop (webview) | Built, working |
| `egui-prototype/` | egui + eframe (Rust → wgpu) | Desktop (native GPU), Web (WebGL) | Building |

## Running

### Dioxus
```bash
cd experiments/dioxus-prototype
cargo run                                    # desktop (webview)
dx serve --no-default-features --features web  # web (WASM)
```

### egui
```bash
cd experiments/egui-prototype
cargo run                  # desktop (native wgpu window)
trunk serve                # web (WASM → WebGL canvas)
```

## Decision Context

See research documents:
- `context/research/dioxus-macroquad-research.md`
- `context/research/egui-research.md`
- `context/research/channel-strategy-research.md`

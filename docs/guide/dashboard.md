# Dashboard

The kaits dashboard is a single-page application with two regions: a fixed left sidebar listing your agents, and a main chat panel occupying the rest of the screen.

## Layout

```
┌──────────────────────┬──────────────────────────────────────────┐
│  kaits               │                                          │
│  Your AI Agent Team  │                                          │
│  ──────────────────  │           Chat Panel                     │
│  [ Agent Card ]      │                                          │
│  [ Agent Card ]      │   (messages appear here)                 │
│  [ Agent Card ]      │                                          │
│                      │                                          │
│                      │  ──────────────────────────────────────  │
│                      │  [ Type a message...          ] [ Send ] │
└──────────────────────┴──────────────────────────────────────────┘
```

The sidebar is fixed at **320 px** wide and does not scroll horizontally. The chat panel fills the remaining viewport width.

## Sidebar

The sidebar contains:

- **App name and tagline** — "kaits / Your AI Agent Team" at the top.
- **Agent cards** — one card per agent defined in `agents/`. Cards appear in alphabetical order by filename.

### Agent Cards

Each card displays:

| Element | Source |
|---|---|
| Avatar | Auto-generated from the first two letters of the agent's `name` |
| Name | `name` field from the agent YAML, capitalised |
| Role | `role` field (e.g. "Researcher", "Project Manager") |
| Level badge | `level` field, colour-coded (junior = green, mid = blue, senior = purple, principal = orange) |
| XP badge | `xp` field, shown as "XP 0", "XP 120", etc. |
| Status badge | `idle` (green) or `thinking` (yellow, animated) — updates in real time while a response is streaming |
| Goal | `goal` field — one-sentence description shown below the badges |
| Skills | Comma-separated list of the agent's `skills` |

**Clicking an agent card** switches the chat panel to that agent's conversation thread. The selected agent is highlighted with an accent-colour border on its card.

## Main Chat Panel

The chat panel has three sub-sections:

1. **Header** — shows the active agent's avatar, name, and role. Updates immediately when you switch agents.
2. **Message area** — a scrollable list of the current conversation. User messages appear right-aligned with an accent background; agent responses appear left-aligned on the default surface colour. Both support Markdown rendering (headings, lists, code blocks, tables).
3. **Input bar** — a text field and Send button anchored to the bottom of the panel. Both are disabled while a response is streaming.

## Theme

kaits uses a dark theme with a blue accent colour, applied globally via:

```python
rx.theme(appearance="dark", accent_color="blue")
```

There is no light-mode toggle in the current release. The theme is defined in `kaits/kaits.py`.

## State Persistence

Agent conversation histories persist for the lifetime of the browser session — they are held in Reflex server-side state and written to the SQLite database (`kaits.db`). This means:

- Histories survive server restarts. Stop and restart `reflex run`; your conversations are still there.
- Each browser tab gets its own independent session. Conversations are not shared between tabs.
- Refreshing the page reconnects to the existing session state; conversations are not lost on refresh.

Explicit per-user persistent storage (with authentication) is planned for Phase 2.

# Virtual Office Floor Plan UI Research — BACK-060 Supplement

**Status:** Research spike — informs dashboard center area design
**Date:** 2026-03-18
**Decision refs:** DEC-020 (company simulation), BACK-060 (dashboard redesign)
**Author:** Researcher agent

---

## 1. Existing Products and Precedents

### 1.1 Human-Focused Virtual Offices

**Gather.town** — Market leader in spatial virtual offices. Top-down 2D view with customizable floor plans. Each team member gets a desk; desk groups map to teams. Persistent visual presence shows who's online and working.

**Sococo** — Enterprise-oriented. Architectural floor plan view (not pixel art) showing offices, conference rooms, common areas. "One glance at your Sococo Map shows everything happening in your online office." Closest to professional aesthetic kaits needs.

**Kumospace** — Spatial audio with room-based proximity. Fully customizable floor templates. Claims 30%+ productivity gains from well-designed virtual layouts.

**Teamflow** — "Digital loft" — draggable apps (task boards, docs) live inside each room, making spatial layout functional.

### 1.2 AI Agent Virtual Offices (Direct Precedents)

**OpenClaw Office** — Most directly relevant. Visual monitoring frontend for multi-agent system that visualizes agent collaboration as a "digital office":
- Agent = Digital Employee, Office = Agent Runtime, Desk = Session, Meeting Pod = Collaboration Context
- SVG-rendered 2D floor plan with desk zones, meeting areas, furniture
- Idle agents "look around, drink coffee"; working agents type with glowing screens; error states show red auras
- Glanceability HUD: metrics overlay visual context — if agent burns tokens too fast, desk "starts to smoke"
- Tech: React 19 + Vite 6, React Three Fiber for 3D, SVG for 2D

**Claw-Empire** — AI agent office simulator orchestrating CLI agents as "virtual autonomous company." User is CEO; agents are employees with desks, meetings, deliverables.

**Star-Office-UI** — "A pixel office for your AI agents: turn invisible work states into a cozy little space."

### 1.3 Simulation Games

**SimTower / Project Highrise** — Cross-section tower management. Rooms color-coded by type, making building understandable at a distance.

**Two Point Hospital** — Staff status visible at a glance, patients visually move through hospital. "Entity flow through rooms" maps to agents moving between functional areas.

---

## 2. Professional Balance Assessment

### The Spectrum

```
Pixel Art Game          Stylized Professional         Raw Architecture
(Gather, Claw-Empire)  (kaits target zone)           (Archilogic, CAD)
    |                        |                              |
 Charming               Clean + Alive                  Clinical
 Fun but toy-like       Enterprise credible            Dry, no personality
```

kaits target: **Sococo's layout clarity + Grafana's status colors + existing dark theme aesthetic**

### Enterprise-Professional Guidelines
- Muted color palette (slate/charcoal walls, soft blue-gray floors)
- Clean architectural lines (thin-stroke SVG walls, no texture patterns, no pixel art)
- Agent dots with initials, not cartoon sprites
- Minimal furniture (1-2 desk shapes per room)
- Typography-driven room labels
- Status via color + subtle animation (pulsing, not walking)
- Dark theme matching existing wireframe

---

## 3. Room Semantics for AI Agents

| Room | Agent Status / Activity | Visual Cue |
|------|------------------------|------------|
| **Dev Office** | Executing a task | Green pulsing dots at desks |
| **QA Lab** | In review / quality gate | Amber dots |
| **PM War Room** | Planning, creating briefings | Blue dots |
| **Research Library** | Research spike | Purple dots |
| **Meeting Room** | Agent-to-agent handoff | Two+ dots close, connection line |
| **Break Room** | Idle, waiting for work | Gray dots, no pulse |
| **Server Room** | Automation, triggers firing | Blinking indicator lights |
| **Manager's Office** | Needs human attention | Amber/red with attention badge |

### Status-to-Room Mapping
```
Executing task       → Dev Office (department area)
In review            → QA Lab
Idle                 → Break Room
Handoff              → Meeting Room
Standing task        → Server Room
Error                → Manager's Office (needs attention)
Watchdog             → Roams between rooms
```

### Department Wings
- Engineering Wing: Dev offices, QA Lab, Server Room
- Management Wing: PM War Room, Manager's Office
- Support Wing: Research Library, Archive Room
- Common Area: Break Room, Meeting Rooms

---

## 4. Technical Feasibility (Reflex)

**SVG/CSS approach (recommended):**
- Reflex supports SVG via `rx.el.svg`, `rx.el.rect`, `rx.el.circle`, `rx.el.path`, `rx.el.text`, `rx.el.g`
- Static SVG template for walls/rooms/labels; dynamic circles for agents
- CSS `@keyframes` for pulse animations (GPU-accelerated)
- `on_click` handlers open detail sidebar
- 50-100 SVG elements render instantly; Reflex re-renders only changed elements
- No external library needed

**Canvas/WebGL:** Overkill for top-down 2D view with dots.

---

## 5. Integration with Dashboard

Floor plan is an **alternative view mode for the Main Content area**, togglable:
1. **Task Flow** view (pipeline: Draft → Ready → Executing → Review → Complete)
2. **Floor Plan** view (top-down office with agent dots)

Activity feed and sidebars remain constant regardless of view mode.

### Minimum Viable Floor Plan
- 6-8 rooms in simple rectangular layout
- Agents as colored circles (12-16px) with 2-letter initials
- Color = status (green/amber/gray/red)
- Click → detail sidebar; hover → tooltip
- CSS pulse on active agents
- Room labels in clean sans-serif
- Thin stroke walls on dark background

### What NOT to Do
- No pixel art or sprites
- No drag-to-move (status determines room automatically)
- No detailed furniture beyond minimal desk shapes
- No 3D or isometric
- No sound effects
- Not the only/default view — it's an option

---

## 6. Sources

- Gather.town, Sococo, Kumospace, Teamflow
- OpenClaw Office (GitHub: WW-AI-Lab/openclaw-office)
- Claw-Empire (GitHub: GreenSheep01201/claw-empire)
- Star-Office-UI (GitHub: ringhyacinth/Star-Office-UI)
- ha-floorplan (Home Assistant SVG floor plan)
- CSS Grid floor plan (CodePen: oliviale/pen/moLrBq)

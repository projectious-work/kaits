# Wireframe Review — Against Simulation UI Research

**Date:** 2026-03-18
**Reviewer:** Developer agent
**Source research:** `context/research/simulation-ui-research.md` (esp. §4, §7, §8)
**Wireframes reviewed:**
- `dashboard-detail-wireframe.png`
- `task-board-wireframe.png`
- `agent-chat-wireframe.png`
- `projects-triggers-wireframe.png`

---

## Scoring Reference

The 10 "alive" characteristics from §4:

1. Real-time animation (pulsing dots, smooth counter increments, progress bars)
2. Persistent clock/timer (heartbeat interval, next tick countdown)
3. Activity feed (scrolling event log with timestamps)
4. Visual flow (tasks/data moving between entities)
5. State-driven aesthetics (color/icon changes on live state)
6. Hover reveals detail (precision values, drill-down previews)
7. Subtle sound design (optional, low weight)
8. Consistent framing (no modal jumps, same zoom level)
9. Undo/replay capability (step backward through state)
10. History visualization (sparklines, trend lines, heatmaps)

---

## 1. Dashboard Detail Wireframe

**File:** `dashboard-detail-wireframe.png`

### What it gets RIGHT

- **Characteristic 2 — Persistent clock:** Header includes heartbeat tick area with next-tick countdown. Strong alignment with §7.1.
- **Characteristic 3 — Activity feed:** Right sidebar shows a scrolling activity log with timestamps and color-coded events. Matches the §7.1 "Right Sidebar (Activity Feed)" spec precisely.
- **Characteristic 5 — State-driven aesthetics:** Color semantics are documented (green = success/complete, amber = warning/attention, red = neutral/heartbeat, blue = primary/action). Status badges on KPI cards (e.g., "Needs Review 2", "Health OK") change with live state.
- **Characteristic 8 — Consistent framing:** Uses a persistent five-zone layout (header, left nav, main content, right sidebar, bottom status bar) with no modals for common operations. Matches §7.1 layout zones exactly.
- **§7.1 compliance:** All five layout zones are present — header bar, left sidebar (navigation + filters), main viewport (task pipeline), right sidebar (activity feed + heartbeat monitor), bottom status bar (agents, queue, cost, alerts).
- **§7.3 animated elements:** Annotations call out pulsing dots, smooth counter animation, and fade-in event items — showing intent even if not executable in a static wireframe.
- **§7.4 no-modals policy:** Interactions list shows "click agent → opens agent chat" and "task detail sidebar" patterns, not modals.
- **§8 Phase 1 (MVP):** Heartbeat clock, KPI cards, agent status, activity feed — all present. Pipeline view replaces the "agent overview graph" but serves the same glanceability purpose.

### What it is MISSING

- **Characteristic 1 — Real-time animation specifics:** The progress bars in the Projects section are static in the wireframe. No callout for smooth-scroll behavior on the activity feed or animated counter increments on KPI cards. These need explicit component-level notes for the implementation ticket.
- **Characteristic 4 — Visual flow:** There is no visualization of tasks moving between agents or between stages. The pipeline shows column counts but no animated transition arrows or flow indicators. §7.1 specifically calls for "edges showing recent task flows."
- **Characteristic 6 — Hover reveals detail:** Hover behavior is not annotated for KPI cards, agent status dots in the right sidebar, or pipeline stage counts. §7.4 requires hover for precision values throughout.
- **Characteristic 9 — Undo/replay:** No replay or step-through controls visible. §8 Phase 4 item, so acceptable for MVP, but should be noted on the backlog.
- **Characteristic 10 — History visualization:** No sparklines on KPI cards, no trend indicator (up/down arrow) beside the counts. §7.2 "Metrics Dashboard" calls for time-series graphs which are entirely absent here; that may be a separate view but the cards themselves lack micro-trends.
- **§7.2 Core Views:** The wireframe covers one view (task pipeline). No indication of how users switch to Timeline, Metrics, or Agent Overview graph views. A view-switcher control is needed in the main content area.
- **Floor plan view toggle:** Referenced in the virtual-office research supplement but absent here. If it becomes a supported view mode, a toggle control needs a home in this layout.

### Specific Suggestions

1. Add sparklines (tiny 7-day trend line) inside each KPI card beneath the count — one SVG path element per card, 40px wide, no axes.
2. Add a view-mode toggle strip above the pipeline (icons: Pipeline | Graph | Timeline | Metrics | Floor Plan). This is the entry point for the §7.2 views.
3. Annotate hover behavior explicitly: KPI cards → tooltip with "updated N seconds ago + breakdown"; pipeline stage headers → tooltip with average dwell time.
4. Add a subtle right-pointing chevron animation or edge highlight when a task transitions between pipeline columns (CSS transition on the count increment is sufficient for Phase 1).
5. The bottom status bar shows "agents" and "queue" but should also display the running cost line ("$X.XX/min") per §7.1 to complete the five-item status bar.

---

## 2. Task Board Wireframe

**File:** `task-board-wireframe.png`

### What it gets RIGHT

- **Characteristic 5 — State-driven aesthetics:** Card borders match task status (priority colors: red/amber/gray). "Failed" column with red badge adds a semantically meaningful column not in the research spec — a good addition.
- **Characteristic 8 — Consistent framing:** Kanban stays on screen; clicking a task opens a right detail panel (not a modal). The right panel shows source, target, description, triggers, event timeline, and action buttons — all inline. This is the best implementation of §7.4's no-modal principle across all four wireframes.
- **Characteristic 3 — Activity feed (per-task):** The event timeline inside the detail panel (task_created → task_assigned → task_started → status_update with timestamps) is a micro activity feed. This is exactly the §7.2 "Agent Detail" event timeline applied at task level.
- **§7.2 Task Board compliance:** Columns match the spec (Draft → Ready → In Review → Executing → Completed) plus a "Failed" extension. Cards show assignee, date, priority badge, and task count per column.
- **§8 Phase 2 interactivity:** Annotations describe drag-card-to-move, new task form, agent/priority dropdowns, filter chips — all Phase 2 features explicitly called out.
- **DEC-024 task-centered UI:** This wireframe is the strongest embodiment of DEC-024. Task is the primary entity; agents appear in context.

### What it is MISSING

- **Characteristic 1 — Real-time animation:** No annotation for counter increments when tasks move columns, no pulsing on "In Review" or "Executing" cards. Cards in active states should visually distinguish themselves.
- **Characteristic 2 — Persistent clock:** The header shows global KPI badges but no heartbeat clock. Even on sub-views, the header should remain consistent with the dashboard wireframe's header spec.
- **Characteristic 4 — Visual flow:** Cards jump between columns on drag; no animation of a card sliding across columns is specified. Should note a 200-300ms CSS transition per §5 (smooth transitions, not bouncy).
- **Characteristic 6 — Hover reveals detail:** The card anatomy annotation covers static display but no hover state. Hovering a card should preview the description and last event without clicking.
- **Characteristic 10 — History visualization:** No per-column throughput metric (e.g., "avg 2.3h in this column"), no trend on the column header count. Even a simple delta indicator ("+3 today") on each column header would satisfy this.
- **§7.2 Board grouping:** Annotations mention "Group by: Agent, Type, Priority" but there is no wireframe showing what grouped view looks like. Worth sketching the "Group by Agent" layout specifically, as it's different enough from the flat kanban.
- **Feedback after completion:** No thumbs-up/thumbs-down inline feedback on "Completed" cards. Per the agent-feedback-xp-research supplement, feedback should appear on completion inline, not via a separate flow.

### Specific Suggestions

1. Add a small status pulse indicator to cards in "Executing" state — a green left-border with subtle CSS pulse, not a sprite.
2. Add hover state annotation: card hover → elevate shadow + show first 2 lines of description + last event timestamp.
3. Add a delta badge to each column header: "Executing 3 (+1 today)" to satisfy history visualization at minimal cost.
4. Add thumbs-up/thumbs-down micro-row to "Completed" cards (visible on hover, or always visible). One click, no modal.
5. Ensure the header is identical to the dashboard wireframe (heartbeat clock included) — the board is a view mode, not a separate page.
6. Annotate the 200-300ms column transition for dragged cards explicitly so the implementation ticket captures the animation requirement.

---

## 3. Agent Chat Wireframe

**File:** `agent-chat-wireframe.png`

### What it gets RIGHT

- **Characteristic 5 — State-driven aesthetics:** Agent status dot ("active" = green) in the header and in the left sidebar agent list. XP bar with level indicator ("Mid", "Guided" autonomy badges) provides rich state-driven visual context.
- **Characteristic 8 — Consistent framing:** Split-panel layout (agent profile left, chat center, agent detail right) keeps all context on screen simultaneously. No modal jumps. Agent detail right panel matches §7.2 "Agent Detail" spec (name, class, autonomy, current task, history, config, recent tasks).
- **§7.2 Agent Detail compliance:** Left panel covers stats (tasks done, success rate, avg time, total XP), personality, config (model, style, tools), and recent tasks with status colors. This is the most complete agent detail view in the set.
- **Characteristic 3 — Activity feed (via recent tasks):** Recent tasks list in the left panel with status dots and relative timestamps ("26 ago", "46 ago", "now") functions as a per-agent activity feed.
- **DEC-026 compliance:** "Edit Agent" button present; model/provider shown (anthropic / claude-sonnet); tools listed. Provider-agnostic display (just shows the value, not hardcoded to Anthropic).
- **Streaming indicator:** "streaming" badge in chat input area acknowledges real-time response rendering — an important liveness signal.

### What it is MISSING

- **Characteristic 1 — Real-time animation:** XP bar is static. Per §4, progress bars should smoothly animate. No callout for XP increment animation on task completion, which is the primary feedback loop for the gamification system.
- **Characteristic 2 — Persistent clock:** Header shows global badges but no heartbeat clock — same gap as the task board. Should be consistent across all views.
- **Characteristic 4 — Visual flow:** Chat view shows agent output in real-time (streaming badge) but no representation of the agent's tool-use flow. §2.2 (CrewAI Studio) explicitly calls for "live execution trace: show what agent is thinking, which tool it calls, what data it receives." This is entirely absent.
- **Characteristic 6 — Hover reveals detail:** No hover annotations on the stats panel, XP bar, or recent task list items.
- **Characteristic 10 — History visualization:** Stats panel shows aggregate numbers (47 tasks, 94% success, 12m avg, 320 XP) but no trend. A 7-day sparkline on success rate or a mini bar chart for task volume per day would lift this significantly.
- **Task-centered framing (DEC-024):** The agent-chat view is the most chat-centered of all wireframes, which is the pattern DEC-024 explicitly deprioritizes. The "Recent Tasks" panel partially compensates, but the primary surface is still the chat window. Consider whether this view should be reframed as "Task Context Chat" — i.e., only accessible by drilling into a specific task, not as a standalone navigation destination.
- **Tool-use visibility:** When the agent is executing (streaming), its tool calls (bash, editor, search) are not visualized. The tools are listed in the config panel but there is no live "Agent is running bash..." indicator in the chat view. §2.1 (LangGraph Studio) and §2.2 (CrewAI Studio) both identify this as a critical differentiator.
- **Feedback mechanism:** No inline thumbs-up/thumbs-down on the agent's responses. Per the XP research supplement, implicit feedback (accept without edit) is more reliable but the explicit signal UI is still needed.

### Specific Suggestions

1. Add an animated XP progress bar: on task completion, the bar fills incrementally over 1-2 seconds with a number pop ("+25 XP") before settling. This is the primary gamification feedback moment.
2. Add a tool-use trace area below the streaming response: collapsible "Ran bash: `pytest`... 3 tests passed" inline. Single line collapsed, expandable. This directly implements the CrewAI Studio pattern from §2.2.
3. Add sparklines to the stats panel: a 7-day task volume bar chart (7 tiny bars, no axes) beside "Tasks Done: 47" provides history visualization at very low cost.
4. Reconsider the navigation placement. If Chat is only accessible from within a task context (DEC-024), it should not be a top-level nav item. Remove it from the left nav; instead, "Open Chat" is a button inside the task detail panel or agent detail panel.
5. Add hover annotation on the success rate stat: hover → "47 completed, 3 failed in last 30 days."
6. Ensure header heartbeat clock is present and consistent with the dashboard wireframe.

---

## 4. Projects & Triggers Wireframe

**File:** `projects-triggers-wireframe.png`

### What it gets RIGHT

- **Characteristic 5 — State-driven aesthetics:** Project status badges (active green, paused, incomplete) and trigger step status badges (PASS green, RUN blue, WAIT amber, FAIL red) are semantically well-mapped and consistent with the broader color system.
- **Characteristic 3 — Activity feed (per trigger):** Trigger cards show pipeline step status with agent attribution ("Agent: Watchdog") and a timestamp ("5m ago"). The `/release` card shows an in-progress multi-step pipeline with each step as a colored badge — this is a compact activity feed for trigger execution.
- **Characteristic 8 — Consistent framing:** Projects list + project detail side-by-side (no modal). Triggers tab shows full-width trigger list with expandable pipeline cards. Clean tab separation (Projects | Triggers) without full page navigation.
- **§7.2 compliance:** The project detail panel matches the §7.2 "Agent Detail" structure adapted for projects: description, repo URL, task breakdown (done/executing/review/draft counts), active tasks list with assignees, trigger associations, action buttons (Pause, Archive, Edit).
- **DEC-026 compliance:** Projects show task count breakdown, repo URLs, and owner. The trigger tab shows `process_ref` references (`/release`, `/quality-gate`) as anchors to process docs, which is the BACK-053 hooks architecture.
- **Characteristic 10 — History visualization:** Project progress bars (e.g., "61 done / 7 todo / 621 tests") provide a lightweight history-in-aggregate view.

### What it is MISSING

- **Characteristic 1 — Real-time animation:** Trigger pipeline steps should animate when a trigger is firing in real-time. The "in progress" badge is present but no callout for step-by-step progression animation. When Watchdog runs a step, the corresponding badge should pulse.
- **Characteristic 2 — Persistent clock:** Same header gap as other wireframes — no heartbeat clock visible.
- **Characteristic 4 — Visual flow:** Trigger pipelines are shown as static badge lists. There is no flow visualization showing: trigger event fires → step 1 runs → step 2 runs → outcome. A simple left-to-right step progression with an animated "current" indicator would satisfy this.
- **Characteristic 6 — Hover reveals detail:** No hover annotations on project cards, progress bars, trigger step badges, or task items in the detail panel.
- **Characteristic 9 — Undo/replay:** Trigger history is absent. The research (§4) specifically calls for replay capability. Past trigger runs (successful and failed) should be accessible — at minimum a "Last 5 runs" expandable section on each trigger card.
- **§7.2 Timeline View:** No timeline showing when triggers fired historically, or how projects' task completion rates trend over time. This is a Phase 4 item but the wireframe would benefit from a note about where it plugs in.
- **Filter/search on triggers:** The wireframe shows "Status" and "Event Type" filter dropdowns but there is no search field for triggers by name. With many process refs, search becomes necessary quickly.
- **Agent assignment to triggers:** The trigger card shows "Agent: Watchdog" but there is no UI affordance for reassigning which agent handles a trigger type. This is a gap between the trigger architecture (BACK-053) and the UI.

### Specific Suggestions

1. Add a "Run history" expandable section to each trigger card: last 3 runs with outcome (pass/fail), timestamp, duration. Satisfies characteristic 9 at low complexity cost.
2. Animate trigger step progression: when a trigger is `in progress`, the current step badge should pulse with a blue ring; completed steps show a static green check. CSS only, no JS state machine required.
3. Add hover annotations on project progress bars: hover → "61 done, 7 todo, 2 in review — last activity 3 hours ago."
4. Add a search input in the triggers tab header alongside the filter dropdowns.
5. Add an "Assigned agent" dropdown on the trigger card (collapsed by default, expand on edit). This closes the gap between trigger definition and agent routing.
6. Consider a mini sparkline in each project card showing task completion velocity (tasks/day over last 14 days) — reinforces §4 characteristic 10 at card level.
7. Ensure header heartbeat clock is present and consistent across all views.

---

## Cross-Wireframe Issues

These gaps appear in all four wireframes and need one shared fix:

| Issue | All 4 wireframes | Fix |
|-------|-----------------|-----|
| No heartbeat clock in header | Yes | Add to the header component spec as non-optional |
| No hover state annotations | Yes | Add a "hover states" annotation block to each wireframe before implementation |
| No view-mode switcher on main content | Dashboard only has it implicitly | Standardize the view-mode toggle strip as part of the main content header |
| Mobile breakpoints not specified | Yes | Add a mobile layout note to at least the dashboard and task board wireframes |

---

## Summary Alignment Table

| Characteristic | Dashboard | Task Board | Agent Chat | Projects/Triggers |
|----------------|-----------|------------|------------|-------------------|
| 1. Animation | Partial | Missing | Missing | Missing |
| 2. Persistent clock | Present | Missing | Missing | Missing |
| 3. Activity feed | Present | Present (per-task) | Present (per-agent) | Present (per-trigger) |
| 4. Visual flow | Missing | Missing | Missing | Missing |
| 5. State aesthetics | Present | Present | Present | Present |
| 6. Hover detail | Missing | Missing | Missing | Missing |
| 7. Sound design | n/a (Phase 4) | n/a | n/a | n/a |
| 8. Consistent framing | Present | Present | Present | Present |
| 9. Undo/replay | Missing | Missing | Missing | Missing |
| 10. History viz | Missing | Missing | Missing | Partial |

**Strongest wireframe:** Dashboard Detail — most complete against §7.1 layout spec.
**Highest DEC-024 alignment:** Task Board — task-centered, no-modal, inline detail.
**Biggest gap globally:** Hover states (characteristic 6) and visual flow (characteristic 4) are missing everywhere and require a dedicated annotation pass before implementation begins.

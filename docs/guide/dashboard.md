# Dashboard

The kaits dashboard (`/`) is the living company overview — a real-time view of your AI agent organization. It loads by default when you open kaits.

## Layout

```
┌───────────────┬───────────────────────────────────────────────┬──────────────┐
│  kaits        │ [KPI: Agents] [Active Tasks] [Done] [Review]  │              │
│  ──────────── │ [Health]                                      │  Heartbeat   │
│  Nav links    │ ───────────────────────────────────────────── │  Panel       │
│               │ [Task Flow] [Office View] (toggle)            │              │
│  Party stats  │                                               │  Budget      │
│               │  Task Flow Pipeline                           │  Panel       │
│  Agent cards  │  Draft | Active | Executing | Review | Done   │              │
│               │                                               │              │
│  + New Agent  │ ───────────────────────────────────────────── │              │
│               │  Activity Feed (event log)                    │              │
└───────────────┴───────────────────────────────────────────────┴──────────────┘
                  Status Bar
```

## Left Navigation Sidebar

The left sidebar is shared across all pages. It contains:

- **kaits heading** with a collapse toggle
- **Navigation links** — Dashboard, Chat, Tasks, Skills, Projects, Settings; the active page is highlighted
- **Party status bar** — team-wide totals: agent count, total XP, and highest level
- **Agent cards** — one card per defined agent
- **New Agent button** — opens the character creator wizard

The sidebar can be collapsed to give more space to the main content area. The collapse state persists within the session.

### Agent Cards

Each card displays the agent's avatar (initials), name, role, level badge (colour-coded), XP progress bar, live status, goal, and skills. The level badge colours are: junior = green, mid = blue, senior = purple, principal = orange/gold.

Clicking an agent card in the `/chat` page switches the conversation to that agent.

## KPI Row

Five metric cards span the full width at the top of the dashboard:

| KPI | What it measures |
|---|---|
| **Agents** | Total number of loaded agents |
| **Active Tasks** | Tasks currently in `assigned`, `executing`, or `in_review` state |
| **Done Today** | `task_completed` events logged today |
| **Needs Review** | Tasks with `requires_human_review = true` in an active state |
| **Health** | System health derived from the failed-task ratio (OK / WARN / CRIT) |

KPIs reload each time the page loads from the database and event log.

## Main View Toggle

Two views are available in the center panel, toggled by the **Task Flow** / **Office View** buttons:

### Task Flow (default)

A kanban-style pipeline with five columns:

| Column | Task statuses |
|---|---|
| Draft | `draft` |
| Active | `ready`, `assigned` |
| Executing | `executing` |
| Review | `in_review`, `paused` |
| Done | `completed` |

Each column shows up to 8 task cards with title, priority badge, target agent, and a human-review indicator. Column headers show the total count for that status group.

### Office View

An SVG virtual floor plan of the virtual company. Rooms are labelled by function:

| Room | Agents placed here |
|---|---|
| Dev Office | Engineers, developers, DevOps |
| QA Lab | QA engineers, testers |
| PM War Room | PMs, product managers, analysts |
| Research Library | Researchers, data roles |
| Server Room | Watchdog, infra agents |
| Meeting Room | No fixed assignment |
| Break Room | Assistants and unclassified agents |
| Manager's Office | Manager role agents |

Room placement uses the agent's `department` field first, then falls back to role keyword matching. Agent avatars (initials) are color-coded by their current task status (idle = gray, executing = green, assigned = blue, in_review = purple, failed = red).

## Activity Feed

The activity feed below the main view shows the last 20 events from the event log, newest first. Each entry shows the time, event type, source, and a human-readable summary. Event types are color-coded: task completed = green, task started/created = blue, task failed = red, handoffs = purple, triggers = orange, heartbeat = gray.

Heartbeat OK events are filtered out as noise.

## Right Sidebar

The right sidebar has two panels:

**Heartbeat panel** — shows the last 10 heartbeat ticks as dots (active/inactive) and the current queue depth (draft + ready tasks).

**Budget panel** — shows the total all-time token spend in USD, number of LLM calls tracked, and any active budget alerts (when spend crosses the configured alert threshold for a budget cap).

## Status Bar

A thin bar at the bottom of the screen shows the current agent count and total event count as a quick system health indicator.

## Theme

kaits uses a dark theme with a blue accent colour, applied globally via:

```python
rx.theme(appearance="dark", accent_color="blue")
```

There is no light-mode toggle in the current release. The theme is defined in `kaits/kaits.py`.

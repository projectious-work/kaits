# User Journeys

This page walks through four representative journeys in kaits — from first-time
setup through daily dispatch work, diagnosing a struggling agent, and delegating
a real research task end-to-end.
Each journey is illustrated with wireframe mockups of the relevant screens.

---

## Journey 1: First-Time Setup & First Chat

**Goal:** Go from a fresh install to a working conversation with your first agent.

**Screens covered:** Settings (API Keys), Character Creator wizard, Chat with streaming response, Skill Tree.

---

### Step 1 — Open Settings and enter your API key

Navigate to **Settings** (`/settings`) from the left sidebar.  The page renders
as a two-column card grid.  Find the **API Keys** card in the right column.

- Paste your Anthropic or OpenAI key into the relevant password field.
- Click **Validate Keys** — the badge next to each key turns green when the key
  is accepted.

!!! info "Session-only storage"
    Keys are stored in environment variables for the current session only.
    They are not persisted to the database.  See
    [Environment Variables](../reference/environment-variables.md) for a
    permanent setup approach.

```
┌─────────────────────────────────────────────────────────────────────┐
│ Settings                                                            │
│  ┌──────────────────────────┐  ┌──────────────────────────────────┐ │
│  │ Company Profile          │  │ API Keys                    [i]  │ │
│  │ Company Name             │  │ Keys stored in env vars          │ │
│  │ [ Acme Corp            ] │  │                                  │ │
│  │ Mission                  │  │ Anthropic API Key                │ │
│  │ [ What does this...    ] │  │ [ sk-ant-•••••••••••••••••••• ] │ │
│  │                          │  │                    ✓ valid       │ │
│  │ [ Save Company Profile ] │  │ OpenAI API Key                   │ │
│  └──────────────────────────┘  │ [ sk-•••••••••••••••••••••••• ] │ │
│                                │                                  │ │
│                                │ [ Validate Keys ]                │ │
│                                └──────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

### Step 2 — Create your first agent with the Character Creator

Click **+ New Agent** at the bottom of the left sidebar to open the Character
Creator dialog.  The wizard has four steps.  See the dedicated
[Character Creator guide](character-creator.md) for full field documentation.

**Step 1 of 4 — Identity**

```
┌────────────────────────────── New Agent  [1 of 4] ──────────────────────┐
│ ① Identity   ② Personality   ③ Configuration   ④ Review                │
│ ─────────────────────────────────────────────────────────────────────── │
│ Identity                                                                │
│ Who is this agent?                                                      │
│                                                                         │
│ Name                                                                    │
│ [ analyst                                                             ] │
│                                                                         │
│ Role                                                                    │
│ [ Data Analyst                                                        ] │
│                                                                         │
│ Goal                                                                    │
│ [ Analyse data, generate reports, surface insights for the team.      ] │
│ [                                                                     ] │
│                                                                         │
│                                                          [ Next → ]     │
└─────────────────────────────────────────────────────────────────────────┘
```

**Step 2 of 4 — Personality**

Fill in **Traits** (tone and persona voice), **Dispositions** (decision biases),
and **Guidelines** (behavioural constraints).  These are free-text fields
interpreted by the LLM at runtime.

**Step 3 of 4 — Configuration**

Choose the model provider, model name, and autonomy level.  New agents start at
**junior** tier; the callout in this step explains which capabilities are gated
until higher tiers are earned through XP.

!!! tip "Junior gate"
    Junior agents are limited to supervised autonomy and Haiku-class models with
    a maximum of 3 tools.  This is enforced at runtime even if you type a higher
    value in the form.

**Step 4 of 4 — Review**

A summary of all fields is shown.  Any gate violations appear as orange callout
warnings.  Click **Create Agent** to persist the agent to the database.

After creation the agent card appears in the sidebar with its name, role, level
badge, XP progress bar, and a small radar thumbnail representing its current
capability profile.

---

### Step 3 — Open Chat and send your first message

Navigate to **Chat** (`/chat`).  Select your new agent by clicking its card in
the sidebar.

```
┌──────────────────┬──────────────────────────────────────────────────────┐
│ kaits            │                                                      │
│ ─────────────── │                 Chat with analyst                    │
│   Dashboard      │ ─────────────────────────────────────────────────── │
│ ► Chat           │                                                      │
│   Tasks       🔔 │  You: Summarise last week's sales data               │
│   Skills         │                                                      │
│   Projects       │  analyst:  Analysing...                              │
│   Settings       │  ▶ [tool: read_file → sales_2026-03-13.csv]  (expand)│
│ ─────────────── │  ▶ [tool: python_exec → summary script]      (expand)│
│ 👥 5  ⚡ 320 XP  │                                                      │
│ ─────────────── │  Here is the weekly summary:                         │
│ analyst          │  • Total revenue: $142k  (+8% WoW)                  │
│ Data Analyst     │  • Top SKU: Widget Pro (34 units)                    │
│ [mid] [busy]     │  • Anomaly: Friday spike +40% vs avg                 │
│ [▓▓▓░░] XP       │                                                      │
│ ┌──────────────┐ │  ████████████████ streaming...                       │
│ │   ◆  ◆      │ │ ─────────────────────────────────────────────────── │
│ │  ◆    ◆     │ │  ⚡ +10 XP  analyst levelled up → mid               │
│ │   ◆  ◆      │ │ ─────────────────────────────────────────────────── │
│ └──────────────┘ │  [ Type a message...                        Send ]  │
└──────────────────┴──────────────────────────────────────────────────────┘
```

The response streams token by token.  Tool calls appear as collapsible trace
rows inline in the message thread — click to expand and inspect the raw tool
input and output.  (See [Chat Interface](chat-interface.md) for details.)

When the agent finishes, an **XP badge** briefly appears below the message
confirming the XP awarded for the completed action.

---

### Step 4 — Check the Skill Tree

Navigate to **Skills** (`/skills`).  Select **analyst** from the agent selector.

The page shows a full-size radar chart (five axes: Quality, Speed, Reliability,
Breadth, Efficiency) alongside the role-based skill tree.  Completed tasks award
XP which flows into both the radar shape and the branching skill tree.

```
┌───────────────────────────────────────────────────────────────────────┐
│ Skill Tree — analyst                                                  │
│                                                                       │
│  [Quality]         Role: Data Analyst  [mid]                         │
│     ◆              ─────────────────────────────────                 │
│  [E]   [B]         Tier 1 (unlocked)                                 │
│     ◆              ✓ Data Reading                                    │
│  [R]   [S]         ✓ Basic Analysis                                  │
│                    ✓ Report Generation                               │
│  (pentagon grows   Tier 2 (in progress)                              │
│   as XP increases) ✓ Statistical Modelling                           │
│                    ○ ML Inference                                     │
│                    ○ Visualisation                                    │
│                    Tier 3 (locked — senior)                          │
│                    🔒 AutoML Pipeline                                 │
│                    🔒 Streaming Ingestion                             │
└───────────────────────────────────────────────────────────────────────┘
```

The pentagon shape reflects measured performance across the five capability
dimensions — a specialist agent produces a spiky shape; a generalist produces a
rounder one.  Locked tiers become available when the agent's level gate advances.

---

![Journey 1 wireframe — Settings, Character Creator, Chat, Skill Tree](../assets/diagrams/journey-1-setup.png)

---

## Journey 2: Daily Operations — Task Dispatch

**Goal:** Review the team's status, assign a task to the best-fit agent, and
follow the task through to completion.

**Screens covered:** Dashboard with KPI cards and Office Floor Plan, Task detail panel, Assignment fit overlay.

---

### Step 1 — Review KPI cards on the Dashboard

Open the **Dashboard** (`/`).  The KPI strip at the top of the content area
shows six metric cards:

| Card | Color | Description |
|---|---|---|
| Agents | blue | Total agents in the roster |
| Active Tasks | blue | Tasks in executing or assigned states |
| Done Today | green | Tasks completed today (with sparkline) |
| Needs Review | orange | Tasks flagged `requires_human_review` |
| Health | green/orange/red | Overall team health badge |
| Cost Today | violet | Token spend since midnight |

Scan the strip to orient yourself.  If **Needs Review** is non-zero, the Tasks
nav link in the sidebar also shows an attention badge.

---

### Step 2 — Switch to Office Floor Plan and read the room

Click the **Office View** toggle button (next to **Task Flow**) in the main
content area.  The PixiJS WebGL canvas replaces the kanban view.

```
┌────────────────────────────────────────────────────────────────────────┐
│ [ Task Flow ]  [ Office View ◄ ]                                       │
│ ┌──────────────────────────────────────────────────────────────────┐   │
│ │  DEV OFFICE              QA LAB          PM WAR ROOM             │   │
│ │  ┌────────────────────┐  ┌──────────────┐  ┌──────────────────┐  │   │
│ │  │   ● DL  ○ FE      │  │  ◌ QA        │  │   ● PM           │  │   │
│ │  │  (busy, pulsing)   │  │ (resting,dim)│  │   (available)    │  │   │
│ │  └────────────────────┘  └──────────────┘  └──────────────────┘  │   │
│ │                                                                   │   │
│ │  MEETING ROOM            RESEARCH LIBRARY   SERVER ROOM          │   │
│ │  ┌──────────────────────┐  ┌─────────────┐  ┌──────────────────┐ │   │
│ │  │                      │  │             │  │                  │ │   │
│ │  └──────────────────────┘  └─────────────┘  └──────────────────┘ │   │
│ └──────────────────────────────────────────────────────────────────┘   │
│  ● available   ● busy (pulsing)   ● returning   ● resting (dim+arc)   │
└────────────────────────────────────────────────────────────────────────┘
```

Each agent is rendered as a colored dot placed in the room that matches their
department.  Visual states mirror the Dispatch-style availability model:

| Dot appearance | Availability state | Meaning |
|---|---|---|
| Bright dot, soft static glow | available | Ready for new tasks |
| Bright dot, pulsing glow | busy | Actively executing a task |
| Dimmed dot, slow fade | returning | Task finished, recovering |
| Dim dot, green cooldown arc | resting | In cooldown — cannot be assigned |

!!! tip "Cooldown arc"
    The green arc drawn around a resting agent drains clockwise as the cooldown
    timer counts down — the same visual language as Dispatch's draining cooldown
    meter.

---

### Step 3 — Open the Tasks page and find an unassigned task

Navigate to **Tasks** (`/tasks`).  Use the filter tabs to narrow the list:
**Ready** shows tasks that are waiting for assignment.

Click a task row to open the **detail panel** on the right.  The panel shows the
briefing, acceptance criteria, source/target routing, status selector, and the
event timeline.

```
┌─────────────────────────────────────┬───────────────────────────────────┐
│ Tasks                               │ Write integration tests           │
│ [All][Draft][Ready][Assigned]...    │ [ready] [medium]                  │
│                                     │ ─────────────────────────────     │
│ Refactor auth module  [executing]   │ Source: human                     │
│ [high]  → dev-lead                  │ Target: (unassigned)              │
│                                     │                                   │
│ ► Write integration tests  [ready]  │ Description                       │
│ [medium]  → (unassigned)            │ Cover new API endpoints added     │
│                                     │ this sprint using httpx patterns. │
│ Add CI pipeline  [draft]            │                                   │
│ [low]                               │ Acceptance Criteria               │
│                                     │ Each endpoint has ≥1 happy path   │
│                                     │ + 1 error test.                   │
│                                     │ ─────────────────────────────     │
│                                     │ Change status: [ready ▼]          │
│                                     │ [👥 Find Best Fit             ]   │
│                                     │ ─────────────────────────────     │
│                                     │ Event Timeline                    │
│                                     │ (no events yet)                   │
└─────────────────────────────────────┴───────────────────────────────────┘
```

---

### Step 4 — Click "Find Best Fit" and compare radar shapes

Click the **Find Best Fit** button.  The **Assignment Panel** slides in from the
right edge, showing:

1. The task's requirement radar (white dashed outline, 120 px).
2. All rostered agents ranked by fit score, each with a thumbnail radar and a
   color-coded fit badge (green ≥ 80 %, yellow 50–79 %, red < 50 %).
3. Clicking a candidate row opens a 200 px **overlay radar** with the agent's
   capability polygon (blue fill) superimposed on the task requirement polygon
   (white dashed), plus a per-dimension breakdown table.

```
┌──────────────────────────────┐
│ 👥 Best Fit Agents         × │
│                              │
│  [task requirement radar]    │
│  ╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌   │
│  Candidates                  │
│                              │
│  ┌────┐ dev-lead     [87%] ✓ │  ← green badge
│  │ ◆  │ Backend Dev          │
│  └────┘                      │
│  ┌────┐ qa-bot        [52%]  │  ← yellow badge
│  │ ◇  │ QA Engineer          │
│  └────┘                      │
│                              │
│  dev-lead  [87%]             │
│  ─ agent   ╌╌ required       │
│                              │
│  ┌─────────────────────────┐ │
│  │     ◆◆◆◆87%◆◆◆◆        │ │  ← blue fill + dashed white
│  └─────────────────────────┘ │
│                              │
│  Quality:     90 / 80  [✓]   │
│  Speed:       80 / 90  [~]   │
│  Reliability: 88 / 70  [✓]   │
│  Breadth:     75 / 60  [✓]   │
│  Efficiency:  92 / 80  [✓]   │
└──────────────────────────────┘
```

The visual comparison is instant: where the blue agent polygon **covers** the
white requirement outline, the agent meets that dimension; gaps indicate
shortfalls.  This is the same pentagon overlay mechanic described in the
[Dispatch research notes](../../context/research/dispatch-game-research.md).

---

### Step 5 — Assign the agent and return to Dashboard

Select **dev-lead** (highest fit score), change the task status to **assigned**
using the status dropdown, then navigate back to the Dashboard.

In the Office Floor Plan, the dev-lead dot transitions from the static glow of
**available** to the pulsing glow of **busy**, confirming the task is executing.

When the task completes, the dot moves through **returning** (slow fade) and then
**resting** (dim, green cooldown arc draining clockwise).  The **Done Today** KPI
card increments and its sparkline updates.

---

![Journey 2 wireframe — Dashboard, Office Floor Plan, Fit Overlay](../assets/diagrams/journey-2-dispatch.png)

---

## Journey 3: Agent Performance & Tuning

**Goal:** Identify a degraded agent, understand the cause through the radar chart,
review the budget panel for cost efficiency signals, and either recover the agent
or create a new one.

**Screens covered:** Office Floor Plan with degraded dot, Agent card with shrunken radar, Full radar overlay with per-dimension breakdown, Settings (Budget & Model).

---

### Step 1 — Spot the degraded agent on the floor plan

On the **Dashboard** Office View, a dim dot with a red warning ring indicates an
agent whose capability profile has degraded.  This can happen after repeated task
failures — capabilities are reduced proportionally to failure rate, mirroring
Dispatch's injury system.

```
  DEV OFFICE                QA LAB
  ┌─────────────────────┐   ┌────────────────────┐
  │  ●  DL  (healthy)   │   │  ◌ AN  (degraded)  │
  │  bright + green glow│   │  dim + ⊘ red ring  │
  └─────────────────────┘   └────────────────────┘
```

The **sidebar agent card** also reflects degraded state: the radar thumbnail in
the card is visibly **smaller** than a healthy agent's thumbnail, and the level
border may show a red tint.  Hover the thumbnail to see the tooltip
`Capability profile: Quality / Speed / Reliability / Breadth / Efficiency`.

---

### Step 2 — Open the full radar chart and read the breakdown

Click the agent card in the sidebar to navigate to the **Skills** page with that
agent selected, or open the Chat page where the full radar is accessible via the
agent's details.

The radar chart renders in overlay mode — the agent's current capability polygon
(blue fill) and, if a task is selected for context, the task requirement outline
(white dashed).  The fit percentage appears in the centre.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Agent Detail — analyst                                               │
│                                                                      │
│   Quality                     Per-dimension breakdown               │
│      ◆                        ────────────────────────              │
│   E     B                     Quality:      38 / 80  [red]          │
│      ◆          38%           Speed:        45 / 70  [red]          │
│   R     S                     Reliability:  50 / 75  [yellow]       │
│   (small polygon               Breadth:      40 / 60  [yellow]      │
│    = degraded state)           Efficiency:   35 / 70  [red]         │
│                                ────────────────────────              │
│                                Capability degraded after             │
│                                repeated failures.                    │
│                                Recovery: rest or retune.             │
└──────────────────────────────────────────────────────────────────────┘
```

The per-dimension table shows **agent score / task requirement** with a colored
badge for coverage quality.  Red badges identify the dimensions most urgently
requiring attention.

!!! warning "Degradation cascades"
    A degraded agent assigned to further tasks will continue to fail, deepening
    the degradation.  Put the agent in a resting state before attempting
    recovery.

---

### Step 3 — Review the budget panel for cost efficiency signals

Navigate to the **Dashboard** and check the **Budget** panel on the right
sidebar, or go to **Settings** > **Budget & Alerts** for the full view.

```
Budget panel
────────────────────────────────────
Today      $1.24   [▓▓░░░░░░] 12%
Week       $6.80   [▓▓▓░░░░░] 14%
Cap        $50.00

Analyst cost/task: $0.42
  — above 7-day avg $0.22
  — possible over-prompting
```

A degraded agent that keeps retrying failed tasks often shows **elevated
cost-per-task** — more tokens consumed per unit of output, often accompanied by
declining success rate.  Cross-check the cost trend against the task completion
rate in the **Done Today** sparkline.

---

### Step 4 — Tune or replace the agent

**Option A — Let the agent recover.**  No action required; set the task status
to `paused` so the agent is not assigned new work.  The availability state will
cycle to `resting` and eventually back to `available`, and the capability scores
will partially recover.

**Option B — Retune the system prompt.**  Navigate to **Settings** and update
the agent's system prompt or autonomy level.  Switching from `autonomous` to
`supervised` reduces the chance of unchecked failure loops.

**Option C — Create a new specialist.**  Click **+ New Agent** in the sidebar.
Use the [Character Creator](character-creator.md) to create a replacement with a
tighter scope: a smaller skill set, a lower autonomy level, and explicit
guidelines constraining the tasks the original agent was failing.

!!! tip "Specialize vs. generalize"
    The radar chart makes this decision visual.  If the failing agent's shape is
    nearly circular (generalist) but the failing tasks require deep spikes in one
    or two dimensions, create a specialist whose pentagon is intentionally spiky
    in those axes.  This is the core insight from the Dispatch progression
    design: a specialist covers their target dimension fully; a generalist covers
    nothing fully.

---

### Step 5 — Adjust budget caps if needed

In **Settings > Budget & Alerts**, add a per-department or per-agent budget cap
to limit runaway spend during a degraded period.  The alert threshold percentage
controls when the orange budget warning badge appears on the Dashboard KPI strip.

---

![Journey 3 wireframe — Degraded agent, Radar chart, Budget settings](../assets/diagrams/journey-3-performance.png)

---

## Journey 4: Delegating a Research Task

**Goal:** Ask for internet research through natural language, have it structured
into a task, matched to the best agent, executed, reviewed, and rewarded.

**Screens covered:** Chat (PM agent), Tasks (fit overlay), Dashboard (floor plan monitoring), Task detail (review + feedback).

---

### Step 1 — Chat with the PM agent to create the task

Open **Chat** (`/chat`) and select the **PM** agent from the sidebar.  Type your
request in natural language:

> "I'd like someone to research company simulation frameworks — how other tools
> model virtual organisations, departments, and economic systems."

```
┌─────────────────────────────────────────────────────────────────────────┐
│  ◄ PM  ●                                             [Voice] [TTS]    │
│─────────────────────────────────────────────────────────────────────────│
│                                                                         │
│  You:  I'd like someone to research company simulation                  │
│        frameworks — virtual orgs, departments, economics.               │
│                                                                         │
│  PM:   I'll create a research task for that. Here's the briefing:       │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │ ✎ TASK CREATED                                                  │    │
│  │ Title: Research company simulation frameworks                   │    │
│  │ Priority: Medium                                                │    │
│  │ Type: research-spike                                            │    │
│  │ Acceptance criteria:                                            │    │
│  │   - Survey ≥3 existing frameworks                               │    │
│  │   - Compare approaches to org modelling                         │    │
│  │   - Summarise relevance to kaits                                │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                         │
│  PM:   The task is ready for assignment. You can find it on the         │
│        Tasks page — I'd recommend the Researcher agent.                 │
│                                                                         │
│  [Type a message...]                                        [Send] [🎤] │
└─────────────────────────────────────────────────────────────────────────┘
```

The PM agent structures your free-form request into a `TaskDefinition` with
title, priority, acceptance criteria, and a process template (`research-spike`).
The task's **requirement profile** is auto-inferred: high **breadth** (wide
survey), high **quality** (structured output), moderate **speed**.

---

### Step 2 — Find the best agent on the Tasks page

Navigate to **Tasks** (`/tasks`).  Your new research task appears in the
**Ready** filter.  Click it to open the detail panel, then click
**Find Best Fit**.

```
┌─────────────────────────────────────────────────────────────────────────┐
│ TASKS                                        [All] [Ready◄] [Active]   │
│─────────────────────────────────────────────────────────────────────────│
│ ┌─────────────────────────┐  ┌──────────────────────────────────────┐  │
│ │ ● Research company      │  │ DETAIL                               │  │
│ │   simulation frameworks │  │                                      │  │
│ │   Medium · research     │  │ Title: Research company simulation   │  │
│ │                         │  │ Priority: Medium                     │  │
│ │                         │  │ Status: ready                        │  │
│ │                         │  │                                      │  │
│ └─────────────────────────┘  │ Requirements:    ⬠ (dashed pentagon) │  │
│                              │  Q:0.7 S:0.4 R:0.5 B:0.9 E:0.3     │  │
│                              │                                      │  │
│                              │ [ Find Best Fit ]                    │  │
│                              │                                      │  │
│                              │ ─── CANDIDATES ──────────────────── │  │
│                              │  1. ⬠ Researcher   93% ██████████▌  │  │
│                              │  2. ⬠ PM           61% ██████▏      │  │
│                              │  3. ⬠ Assistant     47% ████▋       │  │
│                              │                                      │  │
│                              │ ▶ Researcher selected:               │  │
│                              │ ┌──────────────────────────────┐     │  │
│                              │ │    ⬡ agent (filled blue)     │     │  │
│                              │ │    ⬠ task  (dashed white)    │     │  │
│                              │ │        93% FIT               │     │  │
│                              │ │  Q: 85/70  S: 50/40         │     │  │
│                              │ │  R: 70/50  B: 95/90         │     │  │
│                              │ │  E: 60/30                   │     │  │
│                              │ └──────────────────────────────┘     │  │
│                              │                                      │  │
│                              │ [ Assign Researcher ]                │  │
│                              └──────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

The **Researcher** agent ranks first — their pentagon (high breadth + quality)
covers the task's requirement pentagon almost entirely.  The 93% fit score
confirms they are the right choice.  Click **Assign Researcher**.

!!! tip "Pentagon shape matching"
    The Dispatch-inspired radar overlay makes capability matching visual and
    instant.  You don't need to compare numbers — just look for the colored fill
    covering the dashed outline.

---

### Step 3 — Monitor progress on the Dashboard

Switch to **Dashboard** (`/`) and toggle to **Office View**.  The Researcher's
dot in the **Research Library** room is now pulsing with a bright glow — they
are `busy` executing the task.

```
┌────────────────────────────────────────────────────────────────────────┐
│  Agents: 3   Active: 1   Done Today: 2   Needs Review: 0   Health: ● │
│────────────────────────────────────────────────────────────────────────│
│ [ Task Flow ]  [ Office View ◄ ]                                       │
│ ┌──────────────────────────────────────────────────────────────────┐   │
│ │  DEV OFFICE              QA LAB          PM WAR ROOM             │   │
│ │  ┌────────────────────┐  ┌──────────────┐  ┌──────────────────┐  │   │
│ │  │   ○ DL             │  │              │  │   ○ PM           │  │   │
│ │  │   (available)      │  │              │  │   (available)    │  │   │
│ │  └────────────────────┘  └──────────────┘  └──────────────────┘  │   │
│ │                                                                   │   │
│ │  MEETING ROOM            RESEARCH LIBRARY   SERVER ROOM          │   │
│ │  ┌──────────────────────┐  ┌─────────────┐  ┌──────────────────┐ │   │
│ │  │                      │  │  ◉ RS       │  │                  │ │   │
│ │  │                      │  │ (busy,pulse)│  │                  │ │   │
│ │  └──────────────────────┘  └─────────────┘  └──────────────────┘ │   │
│ └──────────────────────────────────────────────────────────────────┘   │
│                                                                        │
│  ACTIVITY FEED                           │  HEARTBEAT                  │
│  ● task_started · Researcher · 14:32     │  Last tick: 14:30           │
│  ● task_created · PM · 14:28             │  Queue: 0                   │
│  ● task_completed · Developer · 13:15    │  ● healthy                  │
└────────────────────────────────────────────────────────────────────────┘
```

The **Activity Feed** shows the `task_started` event in real time.  When the
Researcher finishes, a `task_completed` event appears and the dot transitions
through `returning` (fading glow) to `available` (or `resting` with a cooldown
arc if they've been busy recently).

---

### Step 4 — Review the output and give feedback

Go back to **Tasks** (`/tasks`) and open the completed research task.  The
detail panel shows the deliverable — a structured research document with the
frameworks surveyed, comparisons, and kaits-relevance notes.

Review the output against the acceptance criteria.  If satisfied, click the
**👍** thumbs-up icon on the task.

```
┌──────────────────────────────────────────────────────────────────────┐
│ TASK DETAIL — Research company simulation frameworks     [COMPLETED] │
│──────────────────────────────────────────────────────────────────────│
│                                                                      │
│  Assigned to: Researcher · Completed: 14:47 · Duration: 15m         │
│                                                                      │
│  Deliverable:                                                        │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │ ## Company Simulation Frameworks                             │    │
│  │ 1. Gather.town — spatial office, presence model              │    │
│  │ 2. SimCompanies — department economics, supply chains        │    │
│  │ 3. Virtonomics — org chart simulation, KPI tracking          │    │
│  │ ### Relevance to kaits                                       │    │
│  │ - Department routing maps to SimCompanies model...           │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                                                                      │
│  Acceptance criteria:                                                │
│    ✅ Survey ≥3 existing frameworks                                  │
│    ✅ Compare approaches to org modelling                            │
│    ✅ Summarise relevance to kaits                                   │
│                                                                      │
│  Feedback:  [ 👍 ] [ 👎 ]          XP awarded: +50 (+25% bonus)     │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

!!! info "Feedback drives progression"
    Thumbs-up awards a **+25% XP bonus** on top of the base task-completion XP.
    Thumbs-down triggers a learning event that feeds into the capability scoring
    engine.  Over time, feedback shapes the agent's radar chart — quality and
    reliability scores drift toward their actual performance.

After giving feedback, check the **Researcher's** agent card in the sidebar —
the radar thumbnail may have broadened slightly in the **breadth** dimension,
reflecting another successful research task completed.

---

![Journey 4 wireframe — Chat with PM, Fit overlay, Floor plan monitoring, Review & feedback](../assets/diagrams/journey-4-research.png)

---

## Summary

| Journey | Entry point | Key screens | Core mechanic |
|---|---|---|---|
| 1 — First-Time Setup | Settings | Settings, Creator wizard, Chat, Skills | API key → agent → streaming chat → XP |
| 2 — Task Dispatch | Dashboard | Dashboard (floor plan), Tasks, Assignment panel | KPI → floor map → fit overlay → assign |
| 3 — Performance Tuning | Dashboard | Floor plan, Radar chart, Settings (Budget) | Degraded dot → radar breakdown → retune |
| 4 — Research Delegation | Chat | Chat (PM), Tasks (fit overlay), Dashboard, Task detail | Natural language → task → match → monitor → feedback |

Each journey builds on the previous: you first create agents (Journey 1), then
dispatch tasks to them (Journey 2), respond when they degrade under load
(Journey 3), and delegate real work through natural conversation (Journey 4).

---

*Related pages: [Character Creator](character-creator.md) · [Dashboard](dashboard.md) · [Chat Interface](chat-interface.md) · [Model Configuration](model-configuration.md)*

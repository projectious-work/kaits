# Company Simulation & Economy Game UI Research
## Inspiration for kaits' Dashboard-First Interface

**Date:** 2026-03-17  
**Purpose:** Research UI/UX patterns from business simulation games and agent orchestration tools to design a real-time, visual dashboard for kaits—replacing dialog-driven forms with a living, enterprise-professional experience.

---

## 1. Economy Simulation Games

### 1.1 OpenTTD (Transport Tycoon Deluxe)

**What it does:** Real-time transport company simulation where players build and manage railway/road/air/sea networks to move passengers and cargo.

**Key UI Patterns:**
- **Isometric projection with real-time activity**: Main view shows animated trains moving, ships sailing, vehicles driving—constant visual feedback of operations
- **Compact windows philosophy**: UI is dense but modular; windows overlay on main view without dominating it
- **Status bar with live clock**: Date/time progresses visibly (~1 day per 2.22 seconds), making the world feel alive
- **Multiple company/vehicle info windows**: Lists of trains, ships, aircraft with status indicators grouped by type
- **Financial dashboards accessible on demand**: Company finances screen shows cash flow, profit/loss, vehicle operating costs
- **Minimap for navigation**: Shows overview of entire transportation network with zoom capability

**What kaits could adopt:**
- Real-time clock showing heartbeat intervals and task execution timing
- Status bar showing agents' current activity (e.g., "5 agents executing | 2 in review | 1 idle")
- Animated status indicators (pulsing dots, smooth transitions) for "alive" feeling
- Persistent main viewport with overlaying info panels rather than modal dialogs

**What to avoid:**
- Overly retro aesthetic (1990s) — keep modern
- Cluttered window management with 10+ floating windows open simultaneously

---

### 1.2 Factorio (Factory Automation)

**What it does:** Real-time factory building game where players design production chains and optimize throughput of resources through a sprawling industrial system.

**Key UI Patterns:**
- **Production statistics screen** (Press P): Shows production/consumption rates, trends over time with graphs
- **Flow visualization**: Factory view displays items visually flowing along belts/pipes—provides intuitive throughput understanding
- **Resource tracking**: Both rate (per minute) and absolute counters (total produced/consumed)
- **HUD overlays**: Persistent status showing key metrics without taking screen space
- **External dashboard tools** (Graftorio): Web-based Grafana dashboards monitoring live factory metrics, color-coded by product type

**What kaits could adopt:**
- Rate vs. absolute metrics (e.g., "tasks/hour" vs. "total tasks completed")
- Visual flow diagrams showing task data flowing between agents
- Production-style "efficiency curves" for agent throughput and quality
- Time-series graphs of agent activity with zooming capability
- Web-based external dashboard for monitoring while agents run headless

**What to avoid:**
- Information overload: Too many raw metrics at once without context
- Requiring external tools for basic monitoring (keep it self-contained, but allow export)

---

### 1.3 Victoria 3 (Nation Economy Simulation)

**What it does:** Grand strategy game where players manage a nation's economy, population, trade, and political systems across centuries of simulated history.

**Key UI Patterns:**
- **Dense information architecture**: Complex economic data (GDP, trade routes, market prices, pops' living standards) accessible through layered tabs and filter menus
- **Custom UI skins**: Immersion packs offer visual variety without sacrificing functionality
- **Mods for information density**: Community-built dense market details, trade route visualizations to reduce clicking
- **Temporal scope control**: Players manage time scale (pause/play/speed up) for fine-grained control

**What kaits could adopt:**
- Filterable dashboard views: "All agents," "agents by class," "agents by autonomy level"
- Theme options (dark/light) without sacrificing data clarity
- Expandable detail sections: Click a summary KPI to drill into full metrics
- Time control: Ability to pause heartbeat, step through ticks, or accelerate simulation for testing

**What to avoid:**
- Requiring 20+ mouse clicks to see a single metric
- Overwhelming UI with all complexity visible at once (use progressive disclosure)

---

### 1.4 Game Dev Tycoon (Studio Management)

**What it does:** Manage a game development studio, hire staff, assign them to projects, track morale and productivity.

**Key UI Patterns:**
- **Team allocation sliders**: Visual, drag-based allocation of staff effort to R&D, marketing, game development
- **Effort progress bars**: Shows cumulative effort per employee on current projects
- **Morale/experience indicators**: Per-employee status showing satisfaction, skill level, training
- **Staff limit**: Forces strategic hiring decisions (max 7 per studio)
- **Game report dashboards**: Post-release reports show sales, reviews, audience reach

**What kaits could adopt:**
- **Effort bars for agents**: Show task progress, attention level, workload visually
- **Drag-based task assignment**: Drag a task to an agent rather than form submission
- **Morale/autonomy indicators**: Show each agent's "energy," capability, current focus
- **Historical performance cards**: After task completion, show agent feedback, lessons learned
- **Hiring/scaling UI**: Visual representation of agent pool capacity and utilization

**What to avoid:**
- Oversimplifying to the point of losing meaningful management decisions
- Making staff feel like fungible resources rather than characterized entities

---

### 1.5 Two Point Hospital (Facility Management)

**What it does:** Build and operate hospitals, treat patients with humorous ailments, manage staff, maintain finances.

**Key UI Patterns:**
- **Praised for "seriously impressive" UI**: Critics specifically noted it removes work from management
- **Extensive statistics screens**: Analyze strengths/weaknesses, make rapid adjustments
- **Price adjustment, turnover tracking, loan management**: Financial controls are accessible and immediate
- **Staff status at a glance**: Room assignment, skill level, salary satisfaction
- **Patient flow visualization**: See patients moving through hospital, queuing for treatment

**What kaits could adopt:**
- **Immediate actions dashboard**: Common controls (pause heartbeat, reassign agent, review task) always visible without drilling
- **Strength/weakness cards**: Highlight anomalies (e.g., "Agent X took 4x longer than average on similar tasks")
- **Financial overview**: Show cost of running agents, ROI per task type
- **Activity timeline**: See patients/tasks moving through the system as visual flow

**What to avoid:**
- Burying essential controls in nested menus
- Making basic operations feel tedious

---

### 1.6 Capitalism Lab (Business Empire)

**What it does:** Manage a multi-industry corporation with stock market, real estate, manufacturing, retail divisions.

**Key UI Patterns:**
- **Hover for precise values**: Hover over graph points to see exact metric values (no copy-paste of numbers)
- **Direct field editing**: Click numeric fields to type exact amounts
- **Product pricing dashboard**: Dynamic adjustment of prices across product lines with instant feedback
- **Multi-division view**: Toggle between viewing individual companies and full empire overview
- **Shortcut keys**: Power users have quick access to critical screens without mouse navigation

**What kaits could adopt:**
- **Inline editing**: Click metric to adjust directly (e.g., click agent autonomy level to change it)
- **Hover tooltips with precision**: Show exact task duration, token count, cost on hover
- **Keyboard shortcuts**: F1 to heartbeat view, F2 to tasks, F3 to agents (for power users)
- **Division drill-down**: Overview of all agents → click a class/level to focus on subset
- **Graph interaction**: Hover to see precise values, drag to zoom time ranges

---

### 1.7 Software Inc. (Developer Studio Simulation)

**What it does:** Design and manufacture software/hardware, manage development teams, compete in simulated tech markets.

**Key UI Patterns:**
- **Global search panel**: Ctrl+T to quickly jump to any project, employee, product
- **Dynamic customer review system**: Reviews appear and update in real-time in UI
- **Team room sharing**: If >50% of team tasks overlap on same project, UI suggests shared workspace
- **Project detail window**: Shows team assignment, design document, development status
- **Manager window with options**: Central hub for project configuration and team assignment

**What kaits could adopt:**
- **Global search/command palette**: Ctrl+K to search for agents, tasks, by description
- **Real-time feedback**: Tasks show live status updates (e.g., "Agent X started task Y at 14:32")
- **Smart grouping suggestions**: "These 3 agents work together 80% of the time, assign them to the same team?"
- **Manager/command center**: Central hub for creating tasks, assigning agents, configuring policies

---

## 2. Agent Orchestration & Workflow Automation

### 2.1 LangGraph Studio (Graph-Based Agent IDE)

**What it does:** Visual IDE for designing, debugging, and monitoring LLM agent graphs with real-time state inspection.

**Key UI Patterns:**
- **Flowchart visualization**: Nodes (start, agent, action, end) connected by arrows showing execution flow
- **Live state inspection**: Edit state at any point in execution, re-run nodes for debugging
- **Real-time graph updates**: Code changes instantly reflect in live visualization
- **Step-through debugging**: Interrupt execution or run in debug mode to pause after each step
- **Visual clarity**: Each node color-coded by type, arrows show data flow direction

**What kaits could adopt:**
- **Task execution graph**: Show task→agent→subtask hierarchy with status color-coding
- **State inspection sidebar**: Show task description, requirements, current execution state
- **Step-through simulator**: Pause heartbeat after each agent tick to inspect state changes
- **Drill-down from graph**: Click a node to expand full agent details, event log for that agent
- **Live code reload**: If agent definition changes, immediately show impact in UI

**What to avoid:**
- Cryptic node labels — always be descriptive (e.g., "Plan Task" not "Node 3")
- Cluttered graphs with 50+ nodes (use hierarchical grouping)

---

### 2.2 CrewAI Studio (Multi-Agent Orchestration Platform)

**What it does:** Drag-and-drop platform to build teams of AI agents with tool integration, real-time tracing, and training.

**Key UI Patterns:**
- **Drag-and-drop agent builder**: No coding required; natural language + visual interface
- **Real-time tracing**: Watch agents plan, call tools, interpret results in real-time
- **Training & optimization**: Adjust agent behavior based on human feedback
- **Tool integration sidebar**: Gmail, Teams, Notion, Salesforce, Slack—all available as drop-in tools
- **Workflow export**: Created workflows can be exported as Python code for further customization

**What kaits could adopt:**
- **Task builder UI**: Create tasks via natural language input + guided fields, not YAML
- **Live execution trace**: Show what agent is thinking, which tool it calls, what data it receives
- **Feedback loop**: Mark task outcomes as "good" or "needs improvement" to tune agent behavior
- **Tool library sidebar**: Agents available as tools that can be chained together
- **No-code first**: Let people build with UI; Python for experts who want to customize

**What to avoid:**
- Requiring users to understand JSON/YAML structure
- Making the UI feel like a code editor with flowchart overlay

---

### 2.3 n8n (Workflow Automation)

**What it does:** Open-source workflow automation platform with visual editor, real-time execution monitoring, and alerting.

**Key UI Patterns:**
- **Node-based workflow canvas**: Drag nodes (integrations, conditions, transformations) and connect them
- **Real-time execution dashboard**: Shows execution rate, success rate, error count, 7-day error history
- **Auto-refresh every 30 seconds**: Dashboard stays current without manual refresh
- **Execution history with logs**: Full details: inputs, outputs, duration, resource usage per execution
- **Mobile monitoring app (N8NEYE)**: Push notifications, instant alerts for workflow failures
- **Active/inactive status indicators**: Quick visual scan of which workflows are running

**What kaits could adopt:**
- **Task execution graph with real-time stats**: Show throughput (tasks/hour), success rate, error trend
- **Activity timeline**: 7-day history of task completions, agent activity spikes, anomalies
- **Status badges**: Green/yellow/red for agent health, task status, team capacity
- **Notification system**: Alert human when task enters review, agent fails, capacity threshold crossed
- **Mobile-friendly sync**: Show key metrics on phone (agent status, urgent tasks) with push alerts

---

### 2.4 Grafana (Monitoring & Observability)

**What it does:** Open-source observability platform for visualizing metrics, logs, and traces with real-time dashboards and alerting.

**Key UI Patterns:**
- **150+ data source connectors**: Prometheus, InfluxDB, Postgres, Elasticsearch, etc.
- **Multi-panel dashboards**: Combine time series, heatmaps, gauges, top lists, tables in single view
- **Hover for precision**: Hover over graph to see exact metric values and timestamp
- **Color-coded alerts**: Visual rules evaluate metrics continuously, notify Slack/PagerDuty on threshold breach
- **Template variables**: Same dashboard reusable for different contexts (filter by agent, task type, date range)
- **Dark/light themes**: Professional aesthetics for both daytime and 24/7 monitoring scenarios
- **Mobile app with home screen widgets**: Monitor health without opening full app

**What kaits could adopt:**
- **Time series graphs of agent metrics**: CPU/memory, task duration trends, success rate trends
- **Gauge widgets for current state**: "Agents executing: 5/10", "Tasks queued: 23"
- **Heatmaps for task distribution**: Time-of-day vs. task type matrix showing when agents are busiest
- **Template variables**: Same dashboard for "all agents" or specific agent class/level
- **Threshold-based alerts**: Yellow warning when queue grows, red when agent fails
- **Mobile-accessible metrics**: Show key KPIs on phone with home screen widgets

---

## 3. Enterprise Dashboard & Internal Tools

### 3.1 Linear (Project Management for Teams)

**What it does:** Modern issue tracking and project management platform with speed, real-time collaboration, and multiple views.

**Key UI Patterns:**
- **Multiple view modes**: Kanban board, list view, timeline (Gantt-style) in single workspace
- **Real-time updates**: Every change (comment, status, assignment) reflected instantly across all viewers
- **Clean, fast interface**: Emphasis on keyboard shortcuts and minimal cognitive load
- **Mentions & comments**: Threaded discussion without leaving Linear
- **Public roadmap**: Share project status externally with stakeholders
- **Board → Detail drilling**: Click card in board to expand full details without modal

**What kaits could adopt:**
- **Multiple dashboard views**: Board view for visual task status, timeline for Gantt-style dependencies, list for deep filtering
- **Real-time sync**: All users see same task status update instantly (no refresh required)
- **Emphasis on speed**: Every interaction should feel snappy; no loading spinners between common operations
- **Right-click context menu**: Common actions (assign, prioritize, review) without opening full detail pane
- **Board-to-detail flow**: Click task card to expand sidebar with full context, not modal dialog

---

### 3.2 Retool & Appsmith (Internal Tool Builders)

**What it does:** Low-code platforms for building admin panels, dashboards, and internal tools by combining pre-built components with databases/APIs.

**Key UI Patterns:**
- **Drag-and-drop components**: Tables, forms, charts, buttons without coding
- **Pre-built dashboard templates**: KPI cards, filtered tables, interactive charts as starting point
- **Event-driven interactions**: Click button → run query → update chart (visual wiring)
- **Database/API bindings**: Direct connection to data sources with automatic CRUD operations
- **Permission controls**: Role-based access to sensitive data
- **Mobile-responsive layouts**: Same dashboard works on desktop and phone

**What kaits could adopt:**
- **KPI card library**: Agent count, task throughput, error rate as reusable card components
- **Filtered data tables**: Show tasks, agents, events with sorting, searching, pagination built-in
- **Interactive charts**: Click chart point to drill into details (e.g., click "5 errors" bar to see error list)
- **Form builder for task creation**: Use Retool-style drag-drop components to design task intake form
- **Role-based dashboard variants**: Managers see different metrics than developers

---

## 4. What Makes a Dashboard Feel "Alive" vs. Static

### Key Differentiators from Traditional Enterprise CRUD

**Alive Characteristics:**
1. **Real-time animation**: Counters increment visibly, status dots pulse, progress bars smoothly animate
2. **Persistent clock/timer**: Always-visible time indicator showing simulation progression
3. **Activity feed**: Scrolling log of recent events ("Agent X completed task Y at 14:32")
4. **Visual flow**: Data/tasks visually moving between entities (not just number changing)
5. **State-driven aesthetics**: Colors/icons change based on live state (agent executing = green pulse, agent error = red glow)
6. **Hover reveals detail**: Hover over KPI to see breakdown or drill-down preview
7. **Subtle sound design**: Optional audio cues for task completion, errors (not required, but adds immersion)
8. **Consistent framing**: View world at same zoom level continuously—no jumping between detail and overview
9. **Undo/replay capability**: Ability to replay event log or step backward through state changes
10. **History visualization**: Trend lines, sparklines, or activity heatmaps showing "what was happening"

**Static (to Avoid):**
- Gray disabled states with no clear reason
- Form submission → wait for response → static confirmation message
- Page reload or modal close after action
- Multiple separate windows/tabs for related information
- Numeric-only displays with no context or trend
- Dialog-heavy workflow (every action opens a dialog box)

---

## 5. Enterprise-Professional Aesthetic (Not "Cartoonish")

### Design Principles to Maintain Credibility

1. **Typography**: Use sans-serif fonts (Inter, Roboto, Segoe UI) at appropriate weights; avoid playful fonts
2. **Color palette**: Professional but not gray: consider accent colors that match kaits brand without being neon/flashy
3. **Spacing & hierarchy**: Generous whitespace, clear visual hierarchy, grid-based layout
4. **Icons**: Rounded, modern monoline style (not emoji, not ultra-geometric)
5. **Data visualization**: Standard chart types (line, bar, gauge) with professional color schemes; avoid 3D or pie charts
6. **Motion**: Smooth transitions (200-300ms), not bouncy or overly playful animations
7. **Microcopy**: Clear, professional tone in labels, tooltips, and messages
8. **Dark mode**: Professional dark theme option for 24/7 operations
9. **Glassmorphism sparingly**: Subtle frosted glass effects on overlays, not as primary aesthetic
10. **Avoid game-specific elements**: No exp bars, level numbers, or achievement badges (unless central to RPG vision)

---

## 6. UI Pattern Summary Table

| Pattern | Game Example | Use Case for kaits | Implementation |
|---------|--------------|-------------------|-----------------|
| Real-time clock | OpenTTD (game day) | Heartbeat tick counter | Always visible in header |
| Activity feed | n8n (execution logs) | Recent task/agent events | Right-side scrollable pane |
| Status indicators | RimWorld (colonist bars) | Agent state (executing/idle/reviewing) | Color-coded badges with tooltips |
| Flow visualization | Factorio (belt flow) | Task data movement between agents | SVG directed graph with animate elements |
| KPI cards | Grafana/Retool | High-level metrics | Grid of gauge/counter widgets |
| Drill-down | Linear (issue board) | Task details without modal | Click to expand sidebar, not dialog |
| Timeline view | Victoria 3 / Linear | Task dependencies and schedule | Gantt-style chart with agent swimlanes |
| Keyboard shortcuts | Capitalism Lab / Linear | Power-user productivity | F1–F9 for common views |
| Hover details | Capitalism Lab / Grafana | Metric precision | Tooltip with full context |
| Minimap | OpenTTD | System overview | Shrunk view of entire agent/task graph |

---

## 7. Recommended Dashboard Architecture for kaits

### 7.1 Layout Zones

**Header Bar (Always Visible)**
- Live heartbeat clock (e.g., "Heartbeat: 14:32:45 | Next tick in 00:15")
- Agent count with status breakdown (e.g., "5 executing, 2 paused, 1 error")
- Quick search command palette (Ctrl+K → search agents/tasks)
- Theme toggle, settings, help

**Main Viewport (Central Area)**
- **Agent Overview Graph**: Nodes (agents) with animated status indicators; edges showing recent task flows
  - Color coding: green (executing), yellow (reviewing), gray (idle), red (error)
  - Hover on agent → show workload, current task, autonomy level
  - Drag to assign task or redirect flow

**Right Sidebar (Activity Feed)**
- Recent events scrolling down: "Agent X completed task Y (2m ago)", "Task Z entered review"
- Color-coded by event type: task completion (green), error (red), review pending (yellow)
- Click event to jump to that task/agent in main view

**Left Sidebar (Navigation & Filters)**
- View modes: Overview, By Agent Class, By Task Type, Timeline, Metrics
- Filter chips: "Automation agents", "In-review tasks", "Last 24h"
- Favorites: Pin agents/tasks for quick access

**Bottom Status Bar**
- Current simulation speed (1x, 2x, paused)
- Queue depth: "Tasks queued: 23, avg wait time: 45s"
- Cost running: "Running cost: $2.15/min"
- Last error or alert: "Agent X failed task Y — click to review"

### 7.2 Core Dashboard Views

**1. Agent Overview (Default)**
- Main view: Graph of all agents with status
- Right sidebar: Activity feed
- Left sidebar: Filter by class/autonomy
- Top KPI cards: Total executing, error rate, throughput

**2. Task Board**
- Kanban columns: Draft → Ready → Assigned → In-review → Executing → Completed
- Drag task between columns (not form submission)
- Click task to expand side panel with description, assigned agent, events
- Group by: Agent, Type, Priority

**3. Timeline View**
- Gantt-style: Agents on Y-axis, time on X-axis
- Task blocks: Duration from creation to completion
- Color by status or type
- Hover to see task description, assigned agent
- Drag to reschedule or reassign (if applicable)

**4. Metrics Dashboard**
- KPI cards (top): Total tasks, success rate, avg duration, cost per task
- Time series graphs: Task throughput by hour, agent workload trend
- Heatmap: Time-of-day vs. agent class (when is each class busiest?)
- Gauge: Current agent utilization % (target 70–80%)

**5. Agent Detail (Sidebar)**
- Agent name, class, autonomy level
- Current task (if executing)
- Historical performance: Success rate, avg task duration, cost per task
- Recent events timeline: Task completions, errors, reviews
- Action buttons: Pause heartbeat, reassign task, trigger manual tick

### 7.3 Making It Feel Alive

1. **Animated elements**:
   - Agent nodes pulse while executing (subtle breathing animation)
   - Task count increments smoothly (counter animation, not jump)
   - Progress bars slide smoothly as task progresses
   - Event feed items slide in from bottom with fade-in

2. **Real-time updates**:
   - Heartbeat clock ticks every second visibly
   - Agent status changes instantly reflected (no polling delay)
   - Activity feed updates in real-time as events occur
   - Graph redraw on task completion (edge animates to next agent)

3. **Persistent state**:
   - Main agent graph stays centered and visible (no jumping to modals)
   - Sidebar persists; expand task detail without replacing current view
   - Search/filter state preserved when navigating (Ctrl+K, type "agent-1", then drill down)

4. **Feedback loops**:
   - Hover on KPI card shows "updated 3 seconds ago"
   - Click button → immediate visual feedback (button pulse, status update)
   - Error states show red glow + error message in both status bar and detail pane
   - Hover agent → tooltip shows "6 completed tasks | Last: 45 seconds ago"

### 7.4 Key Design Decisions

**No Modals for Common Operations**
- Instead of "Assign Task" modal: drag task to agent or click task → expand right sidebar
- Instead of "Review Task" dialog: click "Review" button in task detail pane, opens form in sidebar
- Modals only for rare, destructive, or multi-step operations (e.g., "Delete Agent")

**Progressive Disclosure**
- Default view: High-level metrics and agent overview
- Click to expand: Agent details, task history, event log
- Drill-down: Never hide information, always add a layer; don't replace

**Keyboard-First for Power Users**
- Ctrl+K: Command palette (search agents, tasks, actions)
- F1–F9: Preset views (F1=Overview, F2=Board, F3=Timeline, etc.)
- Tab: Navigate between cards without mouse
- Enter: Select or expand focused card

**Mobile-Responsive Breakpoints**
- On phone: Stack sidebar below main view, collapse filters, show essential KPIs only
- On tablet: Two-column layout (agent list + detail)
- On desktop: Full three-column + graph

---

## 8. Implementation Priorities

### Phase 1: Foundation (MVP)
- Real-time heartbeat clock and status indicator
- Agent overview graph (static, non-interactive initially)
- Activity feed of task events
- KPI cards (4–5 key metrics)
- Keyboard shortcuts for main views

### Phase 2: Interactivity
- Drag-and-drop task assignment
- Click agent → expand detail sidebar
- Drill-down from KPI card to filtered data
- Hover tooltips with precision values

### Phase 3: Polish
- Animated counter increments
- Pulsing status indicators
- Smooth graph redraw on state change
- Dark/light theme switcher
- Mobile responsiveness

### Phase 4: Advanced
- Timeline/Gantt view
- Custom filtering and saved views
- Agent skill tree or capability cards
- Replay event log / time-travel debugging

---

## 9. Technical Reference

**Libraries & Patterns to Explore:**
- **Graphs**: Mermaid, Dagre, Cytoscape, or Visx for agent/task flow visualization
- **Real-time updates**: WebSocket or Server-Sent Events (SSE) for heartbeat tick and event stream
- **Animations**: Framer Motion, React Spring for smooth transitions
- **Styling**: CSS Grid for layout zones, CSS Variables for theming
- **State management**: Zustand or Jotai for dashboard state (filters, expanded panes)
- **Charts**: Recharts, Nivo, or Apache ECharts for KPI and time-series visualization

---

## 10. Sources & Inspiration

**Economy & Business Sims:**
- OpenTTD (isometric real-time, network visualization)
- Factorio (flow visualization, production metrics)
- Victoria 3 (economic complexity, modular UI)
- Game Dev Tycoon (staff management, effort sliders)
- Two Point Hospital (praised UX, immediate controls)
- Capitalism Lab (precision interaction, graph hover)
- Software Inc. (global search, dynamic feedback)
- RimWorld (status indicators, visual colonist bar)

**Agent & Workflow Orchestration:**
- LangGraph Studio (graph-based visualization, state inspection)
- CrewAI Studio (drag-drop agent builder, real-time tracing)
- n8n (workflow canvas, real-time execution monitoring)
- Grafana (multi-panel dashboards, real-time metrics, alerts)

**Enterprise & Project Management:**
- Linear (multiple views, real-time collaboration, speed)
- Retool/Appsmith (component-based dashboards, no-code)
- Windmill (auto-generated UIs, execution history)

---

## 11. Key Takeaways

1. **Replace dialogs with persistent sidebar expansions**: Avoid modal-driven workflows; let users drill down in place.

2. **Make the system visibly active**: Real-time clock, animating counters, pulsing status indicators, activity feed—all signal that the world is running.

3. **Graph-based visualization is key**: Show agents and tasks as a network; let users see connections and flow.

4. **KPI cards + drill-down**: High-level metrics always visible; click to see details, filters, or trends.

5. **Keyboard shortcuts for power users**: Ctrl+K, F1–F9 for quick navigation; don't require mouse for common operations.

6. **Professional aesthetic**: Modern sans-serif, generous spacing, muted accent colors, smooth animations (not bouncy).

7. **Mobile-first responsive design**: Same dashboard on phone shows essential info; desktop adds detail panes and graphs.

8. **Real-time feedback loop**: Every action (drag, click, type) gets instant visual response—no waiting for responses or page reloads.

9. **Hover over everything for context**: Precision values, mini-previews, or drill-down hints on hover; don't bury information.

10. **Multiple views serve different roles**: Overview for heads-up status, Board for task-focused work, Timeline for scheduling, Metrics for data analysis.

---

This research document can be saved to `/workspace/context/research/simulation-ui-research.md` and will serve as the foundation for designing kaits' dashboard-first experience.

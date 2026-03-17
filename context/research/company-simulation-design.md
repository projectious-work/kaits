# Company Simulation Design — BACK-027

**Status:** Design spike — informs Phase 3+ architecture
**Date:** 2026-03-17
**Decision ref:** DEC-020 (company simulation as long-term direction)
**Author:** Developer agent

---

## 1. Summary of Findings from BACK-023 Investigation

Before designing the company simulation, it is worth documenting what the BACK-023 investigation revealed about the current "handoff" concept.

**Original intent (pre-DEC-026):** A handoff was a standalone data model — a message passed from one agent to another with context payload, status, and artifacts. Think of it like handing off a file folder.

**Current reality (post-DEC-026):** The unified task model already handles 90% of the original handoff concept:

- `task.source` — who created it
- `task.target` — who executes it
- `task.description` / `task.context` — the context payload
- `task.status` — the handoff status (assigned → executing → completed)
- `event_log` — immutable audit trail of all transitions

**What was missing:** A structured *transition* operation — the act of Agent A explicitly passing a task to Agent B mid-flight, with a summary of what was done and what the next agent needs to know. This is distinct from initial assignment:

- Assignment: PM → Developer ("do this work")
- Handoff: Developer → QA ("I finished my part; here's what I did, here's what QA needs to check")

This remaining gap is implemented in `kaits/handoff.py`. The handoff is NOT a new data model — it is a structured task transition that updates the target and writes rich events to the log.

---

## 2. Company Simulation Vision

### 2.1 Core Metaphor

kaits's company simulation treats AI agents as employees in a virtual organization. The user is the founder/CEO. Agents are organized into departments, work within defined processes, follow an org chart, and grow through experience (RPG leveling, DEC-019).

The simulation bridges three existing concepts:
- **RPG gamification** — agents level up, unlock capabilities, earn XP
- **Task management** — all work flows through the unified task model (DEC-026)
- **Organizational design** — departments, roles, reporting lines, process templates

### 2.2 Why "Simulation"?

A *simulation* implies:
1. **Roles have behavior** — a "QA agent" actually tests things; a "PM agent" actually structures tasks
2. **Processes have templates** — "feature development" follows a defined sequence
3. **Org chart has semantics** — a junior developer reports to a senior developer; escalations follow reporting lines
4. **Company has metrics** — velocity, quality, cost per task, team XP distribution

This is distinct from a simple dashboard. The simulation runs; the user observes and intervenes.

---

## 3. Departments

### 3.1 Department Definition

A department groups agents by function. Departments have:
- **Name** — Engineering, Product, Research, QA, Marketing
- **Head** — the principal agent (senior or principal level) who receives escalations
- **Members** — list of agent names in this department
- **Responsibilities** — what kinds of tasks this department handles (tags/keywords)

### 3.2 Standard Departments

| Department | Typical roles | Primary task types |
|---|---|---|
| Engineering | Developer, Architect, DevOps | Implementation, infrastructure, code review |
| Product | PM, Business Analyst | Task structuring, requirements, roadmap |
| Research | Researcher, Data Analyst | Spikes, market analysis, literature review |
| QA | QA Engineer, Test Automation | Testing, validation, acceptance criteria review |
| Marketing | Marketing Strategist, Copywriter | Content, outreach, campaigns |
| Executive | Personal Assistant, Chief of Staff | Delegation, escalation, synthesis |

### 3.3 Mapping to Current Primitives

Departments map directly onto existing structures:

- **Agent model:** Add `department` field to `AgentDefinition` (string, nullable)
- **Task routing:** `task.target` can be a department name instead of an agent name — the department head assigns to a specific member
- **Event log:** `agent_id` can include department prefix for filtering (e.g., `engineering/developer-1`)
- **No new DB table needed for MVP** — departments are configuration, not persistent entities

### 3.4 What Needs to Be Built

```python
# New field on AgentDefinition (Phase 3)
department: str = ""  # "engineering", "product", "qa", etc.

# Department routing in assistant.py
def route_to_department(task_id: int, department: str) -> bool:
    """Assign a task to a department head for internal routing."""
```

---

## 4. Process Templates

### 4.1 What Is a Process Template?

A process template is a defined sequence of task assignments — a workflow that maps to a real organizational process. Templates encode institutional knowledge: "when we build a feature, this is the order of operations."

### 4.2 Standard Templates

**Feature Development Template:**
```
1. PM: Write task briefing (scope, context, acceptance criteria)
2. Developer: Implement
3. Developer → QA: Handoff with implementation summary
4. QA: Validate against acceptance criteria
5. QA → PM: Handoff with test results
6. PM: Mark complete or return to Developer
```

**Research Spike Template:**
```
1. PM or human: Define research question
2. Researcher: Collect and analyze
3. Researcher → requester: Handoff with findings
4. Requester: Review and decide
```

**Bug Fix Template:**
```
1. Anyone: Report bug (task creation)
2. Developer: Investigate and fix
3. Developer → QA: Handoff for regression check
4. QA: Confirm fix
```

### 4.3 Mapping to Current Primitives

Process templates are sequences of task state transitions with defined handoff points:

```python
@dataclass
class ProcessStep:
    step: int
    role: str           # which department/role handles this step
    description: str    # what this step does
    handoff_to: str     # which role receives the handoff (empty = end)
    requires_human_review: bool = False

@dataclass
class ProcessTemplate:
    name: str
    description: str
    steps: list[ProcessStep]
```

Templates are applied to a task to generate a series of child tasks (using the existing hierarchical task model from BACK-022). Each step becomes a child task with a defined target and handoff protocol.

### 4.4 What Needs to Be Built (Phase 3)

- `kaits/processes.py` — ProcessStep, ProcessTemplate dataclasses
- `apply_template(task_id, template)` — creates child tasks from template steps
- Process template YAML definitions in `agents/processes/`
- UI: template picker when creating a task

---

## 5. Org Chart

### 5.1 Hierarchy Model

The org chart represents reporting relationships between agents. In kaits, this maps to:

- **Authority to assign tasks** — a department head can assign tasks to their members
- **Escalation paths** — if a junior agent is blocked, escalate to their manager
- **XP/mentoring** — principal-level agents can award XP to agents they supervise (DEC-019)

### 5.2 Org Chart Structure

```
CEO (Human)
├── Personal Assistant (Executive)
│   └── Chief of Staff (if created)
├── Head of Engineering (Senior/Principal Developer)
│   ├── Developer (Junior/Mid/Senior)
│   ├── DevOps Engineer
│   └── Architect
├── Head of Product (Senior/Principal PM)
│   ├── PM
│   └── Business Analyst
└── Head of Research (Senior Researcher)
    └── Researcher(s)
```

### 5.3 Mapping to Current Primitives

The org chart maps onto the agent model:

```python
# New field on AgentDefinition (Phase 3)
reports_to: str = ""   # agent name of direct manager (empty = reports to human)
manages: list[str] = field(default_factory=list)  # agent names managed
```

The heartbeat scheduler already uses autonomy levels as a proxy for supervision intensity (DEC-026, BACK-046). The org chart makes this explicit and enables escalation routing.

### 5.4 Escalation Protocol

When an agent is blocked (task status: `paused` or `failed`):
1. Check agent's `reports_to` field
2. If manager exists: create a child task for the manager to review and unblock
3. If no manager or manager also blocked: surface to personal assistant → human

This uses existing primitives: task creation, event logging, and the review flag.

---

## 6. How Everything Maps to Existing Primitives

| Company Simulation Concept | Maps to Existing Primitive | Gap / New needed |
|---|---|---|
| Department | `AgentDefinition.department` field | New field (1 line) |
| Org chart | `AgentDefinition.reports_to` field | New field (1 line) |
| Process template | ProcessTemplate dataclass + child task creation | New module (`processes.py`) |
| Handoff | `kaits/handoff.py` (BACK-023) | **Implemented in this PR** |
| Task routing to dept | `task.target` = department name | Routing logic needed |
| Escalation | Child task creation + event log | Logic on top of existing |
| Team metrics | Queries on event_log + tasks | New aggregation queries |
| Skill tree | `agent.skills` field + unlock gates | BACK-026 |

---

## 7. What Is Missing

In priority order for Phase 3:

### 7.1 Department and Org Chart Fields (Low effort)
Add `department` and `reports_to` to `AgentDefinition`. Update DB schema, YAML serialization, and the character creator wizard. This alone enables a lot of organizational routing logic.

### 7.2 Process Templates Module (Medium effort)
`kaits/processes.py` with `ProcessTemplate`, `ProcessStep`, and `apply_template()`. Templates stored as YAML in `agents/processes/`. UI picker integrated into task creation flow.

### 7.3 Department-Level Task Routing (Medium effort)
Allow `task.target` to specify a department name. The department head's heartbeat or personal assistant routes to an available member. Requires department head detection logic.

### 7.4 Escalation Protocol (Medium effort)
Automatic escalation when a task is paused/failed for too long. Uses heartbeat scheduler + event log to detect stalled tasks. Creates child task for manager.

### 7.5 Team Metrics Dashboard (High effort)
Aggregate statistics: tasks per agent per week, completion rate by department, average XP delta, cost per task. Materializes from event log (same mechanism as BACK-050).

### 7.6 Company Profile (Low effort)
A `kaits/company.py` module with the company's name, mission, departments, org structure. Injected into agent system prompts so agents know they are part of a named organization.

---

## 8. Recommended Build Order

Phase 3 should proceed in this order:

1. **BACK-023 (this PR)** — Handoff protocol. Foundational for multi-agent workflows.
2. **Department + org chart fields** — Cheapest way to enable organizational structure.
3. **Company profile module** — Gives agents organizational context.
4. **Process templates** — Enables standard workflows; depends on handoff + department.
5. **Escalation protocol** — Depends on org chart and heartbeat scheduler.
6. **Team metrics** — Depends on event log richness (BACK-050).

This sequence ensures each item builds on solid foundations rather than speculative abstractions.

---

## 9. What We Consciously Defer

- **Agent-to-agent messaging** outside of task context — not needed; tasks carry all context
- **Separate message queue** — the task model + event log IS the message queue
- **Department DB tables** — departments are configuration; a DB table adds complexity with no gain in Phase 3
- **Automated org chart generation** — user-defined org charts are sufficient; AI-generated org design is Phase 4+

---

## 10. Example: Full Feature Development Walkthrough

To make this concrete, here is how a feature development process would run with current + planned primitives:

```
1. Human (via PA): "I want a Telegram adapter for kaits."

2. PA creates task: title="Telegram adapter", target="head-of-product"
   → EVENT: task_created (source=human, target=head-of-product)

3. PM agent (head-of-product) refines briefing, creates process steps:
   - Child task: "Design Telegram adapter architecture" → target=architect
   - Child task: "Implement Telegram adapter" → target=developer
   - Child task: "QA validation" → target=qa-engineer

4. Architect completes design, creates HANDOFF to developer:
   summary="Architecture done — aiogram 3.x, webhook-based"
   context="See design doc at docs/telegram-architecture.md"
   artifacts=["docs/telegram-architecture.md"]
   → EVENT: handoff_created, task.target updated to developer

5. Developer implements, creates HANDOFF to QA:
   summary="Implementation complete, all tests passing"
   artifacts=["kaits/telegram.py", "tests/test_telegram.py"]
   → EVENT: handoff_created, task.target updated to qa-engineer

6. QA validates, creates HANDOFF back to PM:
   summary="All acceptance criteria met"
   → EVENT: handoff_created, task.status → completed

7. PM closes the task tree. PA surfaces to human: "Telegram adapter done."
```

This entire workflow uses: task model, handoff protocol, event log, heartbeat, and personal assistant. No new primitives beyond BACK-023.

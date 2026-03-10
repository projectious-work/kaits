# Tasks

A task is the fundamental unit of work in kaits. Every meaningful action — from "research competitor pricing" to "deploy the new version" — is a task: tracked, assigned to an agent, and visible in the dashboard.

## Creating a Task

Tasks can be created three ways:

1. **Free-text prompt** — Tell the PM agent what you want in plain language. It analyses your request and structures it into a tracked task with a clear goal, scope, and success criteria.
2. **Dashboard** — Use the task creation form for more structured input when you already know the shape of the work.
3. **Agent-to-agent handoff** — One agent completes its work and passes the output to another agent as a new task (see [Handoffs](handoffs.md)).

The PM agent is the intake point for option 1. You do not need to think about structure — just describe what you want.

## Lifecycle

Every task moves through a defined set of states:

```
Created → Assigned → Running → Completed
                   ↘ Paused ↗
                   ↘ Failed
```

| State | Meaning |
|---|---|
| **Created** | Task is defined but not yet assigned |
| **Assigned** | An agent has been selected and the task is queued |
| **Running** | The agent is actively working on it |
| **Paused** | Waiting for human input or a dependency |
| **Completed** | The agent finished and the output was accepted |
| **Failed** | The agent could not complete the task within its retry budget |

## Hierarchical Structure

Real work is hierarchical. "Build the company website" is not one thing — it is a tree of smaller things. kaits models this naturally: tasks can have subtasks, and subtasks can have their own subtasks.

```
TASK-001: Build company website
├── TASK-002: Design landing page
│   ├── TASK-005: Create hero section copy
│   └── TASK-006: Design responsive layout
├── TASK-003: Implement contact form
└── TASK-004: Deploy to production
```

A parent task is complete only when all its children are complete. The PM agent decomposes high-level tasks automatically. You can inspect, reorder, or restructure the tree in the dashboard.

!!! info "Phase 1 feature"
    Hierarchical task decomposition is a Phase 1 capability. In the MVP, tasks are flat.

## Task Identity

Each task gets a unique `TASK-NNN` identifier. Reference it in conversations, commits, and handoffs to keep everything traceable. The ID follows the task for its full lifetime — from creation through archival.

## What a Task Contains

A structured task record includes:

- **Goal** — what done looks like, stated concisely
- **Assignee** — which agent is responsible
- **Parent** — the task it belongs to, if any
- **Status** — current lifecycle state
- **Context** — relevant files, prior outputs, or references the agent needs
- **Acceptance criteria** — how the human (or PM agent) decides the output is good enough

The PM agent fills these fields from your free-text description. You can edit any field before or after assignment.

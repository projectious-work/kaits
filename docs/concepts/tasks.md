# Tasks

A task is the fundamental unit of work in kaits. Every meaningful action — from "research competitor pricing" to "deploy the new version" — is a task: tracked, assigned to an agent, and visible in the dashboard.

## Creating a Task

Tasks can be created three ways:

1. **Free-text prompt** — Tell the PM agent what you want in plain language. It analyses your request and structures it into a tracked task with a clear goal, scope, and success criteria.
2. **Tasks page** — Use the task creation form at `/tasks` for more structured input when you already know the shape of the work.
3. **Agent-to-agent handoff** — One agent completes its work and passes the output to another agent as a new task (see [Handoffs](handoffs.md)).
4. **Process templates** — Apply a process template to a parent task to auto-generate a sequence of child tasks covering a standard workflow (feature development, bug fix, research spike).

## Lifecycle

Every task moves through a defined set of states:

```
Draft → Ready → Assigned → Executing → Completed
                         ↘ In Review ↗
                         ↘ Paused → Assigned
                         ↘ Failed
```

| State | Meaning |
|---|---|
| **Draft** | Task is defined but not yet ready to assign |
| **Ready** | Task is prepared and queued for assignment |
| **Assigned** | An agent has been selected and the task is queued |
| **In Review** | Waiting for human approval (required by task or agent class) |
| **Executing** | The agent is actively working on it |
| **Paused** | Waiting for human input or a dependency |
| **Completed** | The agent finished and the output was accepted |
| **Failed** | The agent could not complete the task within its retry budget |

## Source and Target

Every task tracks two parties:

- **Source** — who created the task (a human, an agent, or the system)
- **Target** — which agent is responsible for executing it

Any agent can create a task. The target can be an agent name or a department role (resolved by the routing system). This is the foundation of the agent-to-agent delegation model — heartbeat agents discover work and create tasks targeted at other agents.

## Human Review Flag

Tasks can have `requires_human_review = true`. When this flag is set, the task must be explicitly approved by the human before the target agent can execute it. The `/tasks` page shows these tasks with a "Needs Review" indicator and an Execute button.

Tasks assigned to **subscription agents** always have this flag set automatically (DEC-026). This is a legal compliance requirement — subscription-tier LLM licenses (Claude Max, ChatGPT Plus) are for human-initiated use only.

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

A parent task is complete only when all its children are complete. The PM agent decomposes high-level tasks automatically. Process templates generate child task chains with pre-configured target roles, review gates, and handoff notes.

## What a Task Contains

A structured task record includes:

- **Title** — short task name for display
- **Goal** — what done looks like, stated concisely
- **Description** — the full task briefing (scope, context, approach)
- **Acceptance criteria** — how the human (or PM agent) decides the output is good enough
- **Context** — relevant files, prior outputs, or references the agent needs
- **Source** — who created the task
- **Target** — which agent executes it
- **Priority** — low, medium, high, or critical
- **Status** — current lifecycle state
- **Requires human review** — whether execution is gated on human approval
- **Project** — which project this task belongs to (optional)
- **Parent** — the task it belongs to, if any
- **Triggers** — lifecycle hooks that fire on status transitions

The PM agent fills the briefing fields from your free-text description. You can edit any field in the task detail panel before or after assignment.

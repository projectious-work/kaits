# Handoffs

A handoff is a structured message that one agent sends to another when it has finished its part of the work and the output needs to continue somewhere else. It is the inter-agent equivalent of a well-written briefing note: everything the receiving agent needs to pick up immediately, nothing superfluous.

## Why Structured Handoffs

Agents work in sequence. The Researcher finds information; the PM structures it into tasks; the Developer implements. Each transition is a potential point of confusion — context gets lost, instructions get misread, work gets duplicated. A structured handoff eliminates this by making the transfer explicit and complete.

Handoffs also create an audit trail. Every inter-agent communication is logged, traceable, and inspectable in the dashboard.

## Handoff Structure

A handoff contains:

| Field | Purpose |
|---|---|
| `from` | The sending agent |
| `to` | The receiving agent |
| `task_ref` | The `TASK-NNN` this handoff belongs to |
| `status` | One of: `completed`, `blocked`, `needs-input` |
| `summary` | One-paragraph description of what was done |
| `payload` | The actual output — files, data, structured content |
| `notes` | Anything the receiving agent specifically needs to know |

## Handoff Statuses

| Status | Meaning |
|---|---|
| `completed` | Sending agent finished its work; receiving agent can proceed |
| `blocked` | Sending agent could not complete work; receiving agent or human must unblock |
| `needs-input` | Sending agent made progress but requires a decision or additional information before proceeding |

## Example

Here is a typical handoff from the Researcher to the PM after a competitive analysis:

```yaml
from: researcher
to: pm
task_ref: TASK-007
status: completed
summary: |
  Completed competitive analysis of five AI orchestration platforms.
  Key finding: none of the current tools combine RPG-style leveling with
  multi-model support. Full report in payload.
payload:
  - path: research/competitive-analysis-2026-03.md
    type: markdown_report
notes: |
  The LangGraph section is less thorough — their docs are sparse.
  Recommend a follow-up task to evaluate it hands-on if needed.
```

The PM agent receives this, reads the summary and notes, and creates structured tasks from the findings — without having to re-read the full research report to understand the context.

## When Handoffs Are Created

Handoffs are generated automatically by agents at the end of a task when the next step belongs to a different agent. They can also be created manually from the dashboard, or triggered by a human instruction in chat ("hand this off to the PM").

The handoff format is the same regardless of how it is initiated — the structure is always consistent.

!!! tip "Handoffs are task boundaries"
    A good handoff is a complete, self-contained briefing. The receiving agent should be able to start work immediately without asking clarifying questions. If you find agents asking each other for context that should have been in the handoff, the sending agent's task definition probably needs tighter acceptance criteria.

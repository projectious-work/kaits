# Autonomy Boundaries

Not every task should run on autopilot. Some work is high-stakes, some agents are new, and some workflows have natural review points. Autonomy boundaries let you dial in how much independent action an agent takes before checking in with you.

## The Three Modes

### Supervised

The agent shows its plan before doing anything, then waits for your approval at every significant step. Nothing happens without your sign-off.

**When to use:** High-risk actions (production deployments, sending emails, writing to external systems), agents you are evaluating for the first time, unfamiliar task types.

### Guided

The agent executes autonomously but pauses at defined checkpoints — typically at the boundary between major phases or before irreversible actions. You review the state and tell it to continue.

**When to use:** Standard operations where you trust the execution but want visibility at key milestones. This is the default for most tasks.

### Autonomous

The agent runs from start to finish and reports results when done. No interruptions unless it hits an error it cannot resolve.

**When to use:** Trusted, repetitive workflows where you have already reviewed the agent's work on similar tasks. Appropriate for well-understood tasks assigned to Senior or Principal agents.

## How Autonomy is Configured

Autonomy can be set at three levels, with the more specific setting winning:

| Level | How to set | Scope |
|---|---|---|
| **Global default** | `rxconfig` or environment variable | Applies to all agents and tasks |
| **Per agent** | `autonomy` field in the agent YAML | Applies to all tasks assigned to that agent |
| **Per task** | Task creation form or PM agent | Applies to one specific task |

The agent's level sets the autonomy default — so you do not have to configure it manually for every agent:

| Agent level | Default autonomy |
|---|---|
| Junior | Supervised |
| Mid | Guided |
| Senior | Guided |
| Principal | Autonomous |

A Principal agent running a task you have marked as high-risk will still pause for your approval — the per-task setting overrides the agent default.

## The Autonomous Iteration Pattern

For longer, goal-directed tasks, kaits implements an iteration loop inspired by Andrej Karpathy's autoresearch principles:

```
Receive objective
     ↓
Plan (agent outlines approach)
     ↓
Execute (time-boxed work sprint)
     ↓
Evaluate (agent assesses output against acceptance criteria)
     ↓
Accept → Done
Reject → Iterate (back to Execute, up to retry budget)
```

The agent is not just executing instructions — it is evaluating its own output and deciding whether to keep going. This mirrors how a good autonomous employee works: they do not stop at "done"; they stop at "good enough."

In Supervised and Guided modes, the human participates in the Evaluate step. In Autonomous mode, the agent evaluates independently.

!!! tip "Start supervised, earn autonomy"
    When working with a new agent or task type, start in Supervised mode. Once the agent has a track record you trust, promote it to Guided or Autonomous. The level system reinforces this: Juniors start supervised, Principals are trusted to run free.

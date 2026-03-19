"""Department routing and escalation — pure functions for task assignment (BACK-054).

All functions are pure (no DB, no I/O) and operate on in-memory data structures.
"""

from __future__ import annotations

from kaits.agents import AgentDefinition
from kaits.tasks import TaskDefinition


def get_department_agents(
    department: str,
    agents: dict[str, AgentDefinition],
) -> list[AgentDefinition]:
    """Return all agents in a given department, sorted by name."""
    dept_lower = department.lower().strip()
    return sorted(
        [a for a in agents.values() if a.department.lower().strip() == dept_lower],
        key=lambda a: a.name,
    )


def get_department_head(
    department: str,
    agents: dict[str, AgentDefinition],
) -> AgentDefinition | None:
    """Return the department head — the agent with no reports_to, or alphabetical first."""
    members = get_department_agents(department, agents)
    if not members:
        return None
    # Prefer agent with no reports_to (the head)
    for agent in members:
        if not agent.reports_to:
            return agent
    # All have a manager — return alphabetical first
    return members[0]


def resolve_task_target(
    target: str,
    agents: dict[str, AgentDefinition],
) -> str:
    """Resolve a task target to an agent name.

    If target is an agent name, returns it unchanged.
    If target matches a department name, returns the department head.
    Otherwise returns target unchanged.
    """
    if not target:
        return target
    # Direct agent match
    if target in agents:
        return target
    # Department match
    head = get_department_head(target, agents)
    if head is not None:
        return head.name
    # Unresolvable — return as-is
    return target


def create_escalation_task(
    stalled_task: TaskDefinition,
    stalled_agent: AgentDefinition,
    agents: dict[str, AgentDefinition],
) -> TaskDefinition | None:
    """Create an escalation task for a stalled agent's manager.

    Returns None if:
    - The agent has no reports_to
    - The manager is not in the agents dict
    - The agent reports to itself
    """
    if not stalled_agent.reports_to:
        return None
    if stalled_agent.reports_to == stalled_agent.name:
        return None
    if stalled_agent.reports_to not in agents:
        return None

    return TaskDefinition(
        title=f"Escalation: {stalled_task.title}",
        goal=f"Review stalled task from {stalled_agent.name}: {stalled_task.goal}",
        description=(
            f"Task '{stalled_task.title}' (status: {stalled_task.status}) "
            f"assigned to {stalled_agent.name} needs manager review.\n\n"
            f"Original goal: {stalled_task.goal}\n"
            f"Original description: {stalled_task.description}"
        ),
        source=stalled_agent.name,
        target=stalled_agent.reports_to,
        priority="high",
        status="ready",
    )

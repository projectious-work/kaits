"""Audit logging for sandbox tool executions and policy violations (BACK-073)."""

from __future__ import annotations

import logging
from typing import Any

from kaits.event_log import EVENT_SANDBOX_ALLOWED, EVENT_SANDBOX_DENIED, Event, append_event
from kaits.sandbox.policy import PolicyViolation

logger = logging.getLogger(__name__)


def log_tool_execution(
    tool_name: str,
    agent_name: str,
    args: dict[str, Any],
    result: dict[str, Any],
    db_path: str = "kaits.db",
) -> Event:
    """Log a successful tool execution to the event log.

    Args:
        tool_name: The name of the tool that was executed.
        agent_name: The name of the agent that executed the tool.
        args: The arguments passed to the tool.
        result: The result returned by the tool.
        db_path: Path to the SQLite database.

    Returns:
        The persisted Event.
    """
    payload: dict[str, Any] = {
        "tool": tool_name,
        "args": args,
        "result": result,
    }
    logger.debug("Audit: tool execution allowed — tool=%s agent=%s", tool_name, agent_name)
    return append_event(
        event_type=EVENT_SANDBOX_ALLOWED,
        source="sandbox",
        agent_id=agent_name,
        payload=payload,
        db_path=db_path,
    )


def log_policy_violation(
    tool_name: str,
    agent_name: str,
    violation: PolicyViolation,
    db_path: str = "kaits.db",
) -> Event:
    """Log a policy violation to the event log.

    Args:
        tool_name: The name of the tool that triggered the violation.
        agent_name: The name of the agent that attempted the action.
        violation: The PolicyViolation that was raised.
        db_path: Path to the SQLite database.

    Returns:
        The persisted Event.
    """
    payload: dict[str, Any] = {
        "tool": tool_name,
        "action": violation.action,
        "detail": violation.detail,
    }
    logger.warning(
        "Audit: policy violation — tool=%s agent=%s action=%s detail=%s",
        tool_name,
        agent_name,
        violation.action,
        violation.detail,
    )
    return append_event(
        event_type=EVENT_SANDBOX_DENIED,
        source="sandbox",
        agent_id=agent_name,
        payload=payload,
        db_path=db_path,
    )

"""Security sandbox for tool execution — policy-based access control (BACK-073)."""

from kaits.sandbox.audit import log_policy_violation, log_tool_execution
from kaits.sandbox.defaults import default_policy_for_autonomy
from kaits.sandbox.executor import SandboxedExecutor
from kaits.sandbox.policy import PolicyViolation, SecurityPolicy

__all__ = [
    "PolicyViolation",
    "SandboxedExecutor",
    "SecurityPolicy",
    "default_policy_for_autonomy",
    "log_policy_violation",
    "log_tool_execution",
]

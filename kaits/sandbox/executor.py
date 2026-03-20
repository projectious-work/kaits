"""SandboxedExecutor — runs tools and subprocesses within policy constraints (BACK-073)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from kaits.sandbox.audit import log_policy_violation, log_tool_execution
from kaits.sandbox.policy import PolicyViolation, SecurityPolicy
from kaits.sandbox.subprocess_sandbox import SubprocessResult, run_sandboxed

logger = logging.getLogger(__name__)


@dataclass
class SandboxedExecutor:
    """Executes tools and subprocesses under a SecurityPolicy with full audit logging."""

    policy: SecurityPolicy
    db_path: str = "kaits.db"

    def execute_tool(
        self,
        tool_name: str,
        args: dict[str, Any],
        agent_name: str = "",
    ) -> dict[str, Any]:
        """Execute a tool within sandbox policy constraints.

        Checks tool, path, and domain policies before executing. Logs both successful
        executions and violations to the audit event log.

        Args:
            tool_name: The name of the tool to execute.
            args: Arguments to pass to the tool. If args contains a "path" key it is
                checked against policy.check_path. If args contains a "domain" key it is
                checked against policy.check_domain.
            agent_name: The agent requesting the execution (used for audit logging).

        Returns:
            A dict with ``{"status": "ok", "result": {...}}`` on success.

        Raises:
            PolicyViolation: If the tool, path, or domain is denied by policy.
        """
        try:
            self.policy.check_tool(tool_name)

            # Path check — only if args provide a path
            if "path" in args:
                self.policy.check_path(str(args["path"]))

            # Domain check — only if args provide a domain
            if "domain" in args:
                self.policy.check_domain(str(args["domain"]))

            result: dict[str, Any] = {"status": "ok", "result": {}}
            log_tool_execution(tool_name, agent_name, args, result, db_path=self.db_path)
            logger.info("Tool executed: tool=%s agent=%s", tool_name, agent_name)
            return result

        except PolicyViolation as exc:
            log_policy_violation(tool_name, agent_name, exc, db_path=self.db_path)
            raise

    def execute_subprocess(
        self,
        cmd: list[str],
        cwd: str | None = None,
        timeout: int | None = None,
        env: dict[str, str] | None = None,
        agent_name: str = "",
    ) -> SubprocessResult:
        """Execute a subprocess with policy constraints.

        Delegates to subprocess_sandbox.run_sandboxed after verifying the policy
        allows subprocess execution.

        Args:
            cmd: The command and arguments to execute.
            cwd: Working directory. Checked against policy path rules if provided.
            timeout: Timeout in seconds. Capped to policy.max_timeout_seconds.
            env: Environment variables. Sensitive keys are automatically filtered.
            agent_name: The agent requesting the execution (used for logging).

        Returns:
            A SubprocessResult with returncode, stdout, stderr, and timed_out.

        Raises:
            PolicyViolation: If subprocess execution is denied by policy.
        """
        logger.debug("execute_subprocess: cmd=%s agent=%s", cmd, agent_name)
        return run_sandboxed(cmd, self.policy, cwd=cwd, timeout=timeout, env=env)

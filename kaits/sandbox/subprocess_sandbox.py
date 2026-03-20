"""Restricted subprocess execution within a security policy (BACK-073)."""

from __future__ import annotations

import logging
import re
import subprocess
from dataclasses import dataclass

from kaits.sandbox.policy import PolicyViolation, SecurityPolicy

logger = logging.getLogger(__name__)

# Patterns for environment variable keys that should be filtered out.
_SENSITIVE_KEY_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"API.?KEY", re.IGNORECASE),
    re.compile(r"SECRET", re.IGNORECASE),
    re.compile(r"TOKEN", re.IGNORECASE),
    re.compile(r"PASSWORD", re.IGNORECASE),
    re.compile(r"CREDENTIAL", re.IGNORECASE),
]


def _is_sensitive_key(key: str) -> bool:
    """Return True if the environment variable key looks sensitive."""
    return any(pattern.search(key) for pattern in _SENSITIVE_KEY_PATTERNS)


def _filter_env(env: dict[str, str]) -> dict[str, str]:
    """Return a copy of env with sensitive keys removed."""
    return {k: v for k, v in env.items() if not _is_sensitive_key(k)}


@dataclass
class SubprocessResult:
    """Result of a sandboxed subprocess execution."""

    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False


def run_sandboxed(
    cmd: list[str],
    policy: SecurityPolicy,
    cwd: str | None = None,
    timeout: int | None = None,
    env: dict[str, str] | None = None,
) -> SubprocessResult:
    """Execute a subprocess under the given security policy.

    Args:
        cmd: The command and arguments to execute.
        policy: The SecurityPolicy to enforce.
        cwd: Working directory for the subprocess. Checked against policy paths if provided.
        timeout: Timeout in seconds. Capped to policy.max_timeout_seconds.
        env: Environment variables for the subprocess. Sensitive keys are filtered out.

    Returns:
        A SubprocessResult with returncode, stdout, stderr, and timed_out flag.

    Raises:
        PolicyViolation: If subprocess execution is denied by policy, or cwd is denied.
    """
    if not policy.allow_subprocess:
        raise PolicyViolation("subprocess", "Subprocess execution is disabled by policy")

    # Validate cwd against policy path rules
    if cwd is not None:
        policy.check_path(cwd)

    # Cap timeout to policy maximum
    effective_timeout: int = policy.max_timeout_seconds if timeout is None else min(timeout, policy.max_timeout_seconds)

    # Filter environment variables
    filtered_env: dict[str, str] | None = _filter_env(env) if env is not None else None

    logger.debug("Running sandboxed command: %s (cwd=%s, timeout=%s)", cmd, cwd, effective_timeout)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=effective_timeout,
            env=filtered_env,
        )
        return SubprocessResult(
            returncode=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
        )
    except subprocess.TimeoutExpired as exc:
        logger.warning("Sandboxed subprocess timed out after %ss: %s", effective_timeout, cmd)
        return SubprocessResult(
            returncode=-1,
            stdout=exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
            stderr=exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or ""),
            timed_out=True,
        )

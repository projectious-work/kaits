"""Security policy — defines what a sandboxed agent is allowed to do (BACK-073)."""

from __future__ import annotations

import fnmatch
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class PolicyViolation(Exception):
    """Raised when an action violates the security policy."""

    def __init__(self, action: str, detail: str) -> None:
        self.action = action
        self.detail = detail
        super().__init__(f"Policy violation [{action}]: {detail}")


@dataclass
class SecurityPolicy:
    """Defines what a sandboxed agent is allowed to do."""

    name: str = "default"
    allowed_paths: list[str] = field(default_factory=list)  # glob patterns for file access
    denied_paths: list[str] = field(default_factory=list)  # explicit denials (override allowed)
    allowed_domains: list[str] = field(default_factory=list)  # for network access
    allowed_tools: list[str] = field(default_factory=list)  # tool names the agent may invoke
    denied_tools: list[str] = field(default_factory=list)  # explicit denials
    max_timeout_seconds: int = 300  # max allowed subprocess timeout
    allow_network: bool = False  # global network toggle
    allow_subprocess: bool = False  # global subprocess toggle
    allow_file_write: bool = False  # can write to allowed_paths

    def check_path(self, path: str) -> None:
        """Raise PolicyViolation if path is not allowed.

        Args:
            path: The file path to check against policy patterns.

        Raises:
            PolicyViolation: If the path matches a denied pattern or is not in allowed_paths.
        """
        # Check denied_paths first — they always override allowed
        for pattern in self.denied_paths:
            if fnmatch.fnmatch(path, pattern):
                logger.warning("Path denied by policy: %s (pattern: %s)", path, pattern)
                raise PolicyViolation("file_access", f"Path '{path}' is denied by pattern '{pattern}'")

        # If no allowed_paths defined, anything not denied is permitted
        if not self.allowed_paths:
            return

        # Check allowed_paths — at least one must match
        for pattern in self.allowed_paths:
            if fnmatch.fnmatch(path, pattern):
                return

        logger.warning("Path not in allowed list: %s", path)
        raise PolicyViolation("file_access", f"Path '{path}' is not in allowed_paths")

    def check_domain(self, domain: str) -> None:
        """Raise PolicyViolation if domain is not allowed.

        Args:
            domain: The domain name to check against policy.

        Raises:
            PolicyViolation: If network is disabled or the domain is not in allowed_domains.
        """
        if not self.allow_network:
            logger.warning("Network access denied by policy for domain: %s", domain)
            raise PolicyViolation("network_access", "Network access is disabled by policy")

        # If no allowed_domains defined, all domains are permitted when network is on
        if not self.allowed_domains:
            return

        if domain not in self.allowed_domains:
            logger.warning("Domain not in allowed list: %s", domain)
            raise PolicyViolation("network_access", f"Domain '{domain}' is not in allowed_domains")

    def check_tool(self, tool_name: str) -> None:
        """Raise PolicyViolation if tool is not allowed.

        Args:
            tool_name: The tool name to check against policy.

        Raises:
            PolicyViolation: If the tool is in denied_tools or not in allowed_tools.
        """
        # Check denied_tools first — they always override allowed
        if tool_name in self.denied_tools:
            logger.warning("Tool denied by policy: %s", tool_name)
            raise PolicyViolation("tool_use", f"Tool '{tool_name}' is in denied_tools")

        # If allowed_tools is empty, all tools (not explicitly denied) are permitted
        if not self.allowed_tools:
            return

        if tool_name not in self.allowed_tools:
            logger.warning("Tool not in allowed list: %s", tool_name)
            raise PolicyViolation("tool_use", f"Tool '{tool_name}' is not in allowed_tools")

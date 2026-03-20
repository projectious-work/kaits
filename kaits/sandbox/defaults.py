"""Default security policies per autonomy level (BACK-073)."""

from __future__ import annotations

import logging

from kaits.sandbox.policy import SecurityPolicy

logger = logging.getLogger(__name__)

# Matches VALID_AUTONOMY from kaits/agents.py
_VALID_AUTONOMY = ("supervised", "guided", "autonomous")


def default_policy_for_autonomy(autonomy: str) -> SecurityPolicy:
    """Return a default SecurityPolicy for the given autonomy level.

    Args:
        autonomy: One of "supervised", "guided", or "autonomous". Unknown values
            fall back to the "supervised" policy.

    Returns:
        A SecurityPolicy configured with sane defaults for the autonomy level.
    """
    if autonomy not in _VALID_AUTONOMY:
        logger.warning("Unknown autonomy level '%s', falling back to 'supervised'", autonomy)
        autonomy = "supervised"

    if autonomy == "supervised":
        return SecurityPolicy(
            name="supervised",
            allow_subprocess=False,
            allow_network=False,
            allow_file_write=False,
            allowed_tools=["search", "read_file"],
            allowed_paths=["/tmp/*"],
            max_timeout_seconds=30,
        )

    if autonomy == "guided":
        return SecurityPolicy(
            name="guided",
            allow_subprocess=True,
            allow_network=True,
            allow_file_write=False,
            allowed_domains=["api.anthropic.com", "api.openai.com"],
            allowed_tools=["search", "read_file", "write_file", "execute"],
            allowed_paths=["/tmp/*", "./workspace/*"],
            denied_paths=["/etc/*", "/root/*", "*.env", "*credentials*", "*secret*"],
            max_timeout_seconds=120,
        )

    # autonomous
    return SecurityPolicy(
        name="autonomous",
        allow_subprocess=True,
        allow_network=True,
        allow_file_write=True,
        allowed_tools=[],  # empty = all allowed
        denied_paths=["/etc/shadow", "/etc/passwd", "*.pem", "*.key", "*credentials*", "*secret*"],
        denied_tools=["rm_rf", "format_disk"],
        max_timeout_seconds=300,
    )

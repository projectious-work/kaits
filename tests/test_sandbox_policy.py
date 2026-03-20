"""Tests for kaits.sandbox.policy — SecurityPolicy and PolicyViolation (BACK-073)."""

import pytest

from kaits.sandbox.policy import PolicyViolation, SecurityPolicy

# ---------------------------------------------------------------------------
# PolicyViolation
# ---------------------------------------------------------------------------


def test_policy_violation_exception_message() -> None:
    exc = PolicyViolation("file_access", "path '/etc/passwd' is denied")
    assert "file_access" in str(exc)
    assert "/etc/passwd" in str(exc)
    assert exc.action == "file_access"
    assert exc.detail == "path '/etc/passwd' is denied"


def test_policy_violation_is_exception() -> None:
    with pytest.raises(PolicyViolation):
        raise PolicyViolation("tool_use", "tool not allowed")


# ---------------------------------------------------------------------------
# SecurityPolicy defaults
# ---------------------------------------------------------------------------


def test_policy_defaults() -> None:
    policy = SecurityPolicy()
    assert policy.name == "default"
    assert policy.allowed_paths == []
    assert policy.denied_paths == []
    assert policy.allowed_domains == []
    assert policy.allowed_tools == []
    assert policy.denied_tools == []
    assert policy.max_timeout_seconds == 300
    assert policy.allow_network is False
    assert policy.allow_subprocess is False
    assert policy.allow_file_write is False


# ---------------------------------------------------------------------------
# check_path
# ---------------------------------------------------------------------------


def test_check_path_allowed() -> None:
    policy = SecurityPolicy(allowed_paths=["/tmp/*"])
    policy.check_path("/tmp/foo.txt")  # should not raise


def test_check_path_denied_by_denied_paths() -> None:
    policy = SecurityPolicy(allowed_paths=["/tmp/*"], denied_paths=["/tmp/secret*"])
    with pytest.raises(PolicyViolation) as exc_info:
        policy.check_path("/tmp/secret_file.txt")
    assert exc_info.value.action == "file_access"


def test_check_path_denied_override_allowed() -> None:
    """denied_paths override allowed_paths."""
    policy = SecurityPolicy(
        allowed_paths=["/workspace/*"],
        denied_paths=["*credentials*"],
    )
    with pytest.raises(PolicyViolation):
        policy.check_path("/workspace/credentials.json")


def test_check_path_not_in_allowed() -> None:
    policy = SecurityPolicy(allowed_paths=["/tmp/*"])
    with pytest.raises(PolicyViolation) as exc_info:
        policy.check_path("/etc/passwd")
    assert exc_info.value.action == "file_access"


def test_check_path_empty_allowed_permits_all() -> None:
    """Empty allowed_paths means everything not explicitly denied is OK."""
    policy = SecurityPolicy(allowed_paths=[], denied_paths=["/etc/shadow"])
    policy.check_path("/home/user/file.txt")  # should not raise


def test_check_path_glob_pattern_matching() -> None:
    policy = SecurityPolicy(allowed_paths=["./workspace/*"])
    policy.check_path("./workspace/project/file.py")  # matches


# ---------------------------------------------------------------------------
# check_domain
# ---------------------------------------------------------------------------


def test_check_domain_network_disabled() -> None:
    policy = SecurityPolicy(allow_network=False)
    with pytest.raises(PolicyViolation) as exc_info:
        policy.check_domain("api.anthropic.com")
    assert exc_info.value.action == "network_access"


def test_check_domain_allowed() -> None:
    policy = SecurityPolicy(allow_network=True, allowed_domains=["api.anthropic.com"])
    policy.check_domain("api.anthropic.com")  # should not raise


def test_check_domain_denied() -> None:
    policy = SecurityPolicy(allow_network=True, allowed_domains=["api.anthropic.com"])
    with pytest.raises(PolicyViolation) as exc_info:
        policy.check_domain("evil.example.com")
    assert exc_info.value.action == "network_access"


def test_check_domain_empty_allowed_permits_all() -> None:
    """Empty allowed_domains with network enabled means all domains OK."""
    policy = SecurityPolicy(allow_network=True, allowed_domains=[])
    policy.check_domain("any.domain.com")  # should not raise


# ---------------------------------------------------------------------------
# check_tool
# ---------------------------------------------------------------------------


def test_check_tool_allowed() -> None:
    policy = SecurityPolicy(allowed_tools=["search", "read_file"])
    policy.check_tool("search")  # should not raise


def test_check_tool_denied() -> None:
    policy = SecurityPolicy(allowed_tools=["search"], denied_tools=["rm_rf"])
    with pytest.raises(PolicyViolation) as exc_info:
        policy.check_tool("rm_rf")
    assert exc_info.value.action == "tool_use"


def test_check_tool_denied_override_allowed() -> None:
    """denied_tools override allowed_tools."""
    policy = SecurityPolicy(allowed_tools=["search", "execute"], denied_tools=["execute"])
    with pytest.raises(PolicyViolation):
        policy.check_tool("execute")


def test_check_tool_not_in_allowed() -> None:
    policy = SecurityPolicy(allowed_tools=["search"])
    with pytest.raises(PolicyViolation) as exc_info:
        policy.check_tool("write_file")
    assert exc_info.value.action == "tool_use"


def test_check_tool_empty_allowed_means_all() -> None:
    """Empty allowed_tools means all tools (not denied) are permitted."""
    policy = SecurityPolicy(allowed_tools=[], denied_tools=["rm_rf"])
    policy.check_tool("any_tool")  # should not raise


def test_check_tool_empty_allowed_still_blocks_denied() -> None:
    policy = SecurityPolicy(allowed_tools=[])
    policy.denied_tools = ["format_disk"]
    with pytest.raises(PolicyViolation):
        policy.check_tool("format_disk")

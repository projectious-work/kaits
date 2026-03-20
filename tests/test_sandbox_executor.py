"""Tests for kaits.sandbox.executor — SandboxedExecutor (BACK-073)."""

from unittest.mock import patch

import pytest

from kaits.db import init_db
from kaits.sandbox.executor import SandboxedExecutor
from kaits.sandbox.policy import PolicyViolation, SecurityPolicy


@pytest.fixture
def db_path(tmp_path: pytest.TempPathFactory) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


@pytest.fixture
def permissive_policy() -> SecurityPolicy:
    return SecurityPolicy(
        name="permissive",
        allow_subprocess=True,
        allow_network=True,
        allow_file_write=True,
        allowed_tools=[],  # empty = all allowed
        max_timeout_seconds=30,
    )


@pytest.fixture
def restricted_policy() -> SecurityPolicy:
    return SecurityPolicy(
        name="restricted",
        allow_subprocess=False,
        allow_network=False,
        allow_file_write=False,
        allowed_tools=["search"],
        allowed_paths=["/tmp/*"],
        max_timeout_seconds=30,
    )


def test_execute_tool_success(permissive_policy: SecurityPolicy, db_path: str) -> None:
    executor = SandboxedExecutor(policy=permissive_policy, db_path=db_path)
    result = executor.execute_tool("any_tool", {"data": "value"}, agent_name="agent-a")
    assert result["status"] == "ok"


def test_execute_tool_violation_logged(restricted_policy: SecurityPolicy, db_path: str) -> None:
    executor = SandboxedExecutor(policy=restricted_policy, db_path=db_path)
    with patch("kaits.sandbox.executor.log_policy_violation") as mock_log:
        with pytest.raises(PolicyViolation):
            executor.execute_tool("forbidden_tool", {}, agent_name="agent-b")
        mock_log.assert_called_once()
        call_args = mock_log.call_args
        assert call_args[0][0] == "forbidden_tool"
        assert call_args[0][1] == "agent-b"


def test_execute_tool_success_logged(permissive_policy: SecurityPolicy, db_path: str) -> None:
    executor = SandboxedExecutor(policy=permissive_policy, db_path=db_path)
    with patch("kaits.sandbox.executor.log_tool_execution") as mock_log:
        executor.execute_tool("search", {"query": "test"}, agent_name="agent-c")
        mock_log.assert_called_once()
        call_args = mock_log.call_args
        assert call_args[0][0] == "search"
        assert call_args[0][1] == "agent-c"


def test_execute_tool_path_check(restricted_policy: SecurityPolicy, db_path: str) -> None:
    """Path in args is checked against policy."""
    executor = SandboxedExecutor(policy=restricted_policy, db_path=db_path)
    # search is allowed, but path /etc/passwd is outside /tmp/*
    with pytest.raises(PolicyViolation) as exc_info:
        executor.execute_tool("search", {"path": "/etc/passwd"}, agent_name="agent-d")
    assert exc_info.value.action == "file_access"


def test_execute_tool_path_allowed(restricted_policy: SecurityPolicy, db_path: str) -> None:
    executor = SandboxedExecutor(policy=restricted_policy, db_path=db_path)
    result = executor.execute_tool("search", {"path": "/tmp/data.txt"}, agent_name="agent-e")
    assert result["status"] == "ok"


def test_execute_tool_domain_check(db_path: str) -> None:
    """Domain in args is checked against network policy."""
    policy = SecurityPolicy(
        name="network-restricted",
        allow_network=True,
        allowed_domains=["api.anthropic.com"],
        allowed_tools=[],
    )
    executor = SandboxedExecutor(policy=policy, db_path=db_path)
    with pytest.raises(PolicyViolation) as exc_info:
        executor.execute_tool("web_fetch", {"domain": "evil.example.com"}, agent_name="agent-f")
    assert exc_info.value.action == "network_access"


def test_execute_subprocess_success(permissive_policy: SecurityPolicy, db_path: str) -> None:
    executor = SandboxedExecutor(policy=permissive_policy, db_path=db_path)
    result = executor.execute_subprocess(["echo", "sandbox"], agent_name="agent-g")
    assert result.returncode == 0
    assert "sandbox" in result.stdout


def test_execute_subprocess_denied(restricted_policy: SecurityPolicy, db_path: str) -> None:
    executor = SandboxedExecutor(policy=restricted_policy, db_path=db_path)
    with pytest.raises(PolicyViolation) as exc_info:
        executor.execute_subprocess(["echo", "denied"], agent_name="agent-h")
    assert exc_info.value.action == "subprocess"


def test_execute_subprocess_timeout_capped(db_path: str) -> None:
    policy = SecurityPolicy(
        name="capped",
        allow_subprocess=True,
        max_timeout_seconds=5,
    )
    executor = SandboxedExecutor(policy=policy, db_path=db_path)
    # timeout=9999 should be capped to 5s — command completes fast
    result = executor.execute_subprocess(["echo", "quick"], timeout=9999, agent_name="agent-i")
    assert result.returncode == 0

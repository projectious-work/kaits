"""Tests for kaits.sandbox.defaults — default_policy_for_autonomy (BACK-073)."""

from kaits.sandbox.defaults import default_policy_for_autonomy


def test_supervised_policy() -> None:
    policy = default_policy_for_autonomy("supervised")
    assert policy.name == "supervised"
    assert not policy.allow_subprocess
    assert not policy.allow_network
    assert not policy.allow_file_write
    assert "search" in policy.allowed_tools
    assert "read_file" in policy.allowed_tools
    assert "/tmp/*" in policy.allowed_paths
    assert policy.max_timeout_seconds == 30


def test_guided_policy() -> None:
    policy = default_policy_for_autonomy("guided")
    assert policy.name == "guided"
    assert policy.allow_subprocess
    assert policy.allow_network
    assert not policy.allow_file_write
    assert "api.anthropic.com" in policy.allowed_domains
    assert "write_file" in policy.allowed_tools
    assert "execute" in policy.allowed_tools
    assert "/tmp/*" in policy.allowed_paths
    assert "*.env" in policy.denied_paths
    assert "*credentials*" in policy.denied_paths
    assert policy.max_timeout_seconds == 120


def test_autonomous_policy() -> None:
    policy = default_policy_for_autonomy("autonomous")
    assert policy.name == "autonomous"
    assert policy.allow_subprocess
    assert policy.allow_network
    assert policy.allow_file_write
    assert policy.allowed_tools == []  # empty = all allowed
    assert "*.key" in policy.denied_paths
    assert "*credentials*" in policy.denied_paths
    assert "rm_rf" in policy.denied_tools
    assert "format_disk" in policy.denied_tools
    assert policy.max_timeout_seconds == 300


def test_invalid_autonomy_returns_supervised() -> None:
    policy = default_policy_for_autonomy("unknown_level")
    assert policy.name == "supervised"
    assert not policy.allow_subprocess
    assert not policy.allow_network

"""Tests for kaits.sandbox.subprocess_sandbox — run_sandboxed (BACK-073)."""

import pytest

from kaits.sandbox.policy import PolicyViolation, SecurityPolicy
from kaits.sandbox.subprocess_sandbox import SubprocessResult, run_sandboxed


@pytest.fixture
def subprocess_policy() -> SecurityPolicy:
    return SecurityPolicy(
        name="test",
        allow_subprocess=True,
        allow_network=True,
        allowed_paths=["/tmp/*", "/bin/*", "/usr/*"],
        max_timeout_seconds=10,
    )


def test_run_sandboxed_success(subprocess_policy: SecurityPolicy) -> None:
    result = run_sandboxed(["echo", "hello"], policy=subprocess_policy)
    assert isinstance(result, SubprocessResult)
    assert result.returncode == 0
    assert "hello" in result.stdout
    assert not result.timed_out


def test_run_sandboxed_subprocess_disabled() -> None:
    policy = SecurityPolicy(allow_subprocess=False)
    with pytest.raises(PolicyViolation) as exc_info:
        run_sandboxed(["echo", "hello"], policy=policy)
    assert exc_info.value.action == "subprocess"


def test_run_sandboxed_timeout(subprocess_policy: SecurityPolicy) -> None:
    """A command that exceeds the timeout returns timed_out=True."""
    # Use a short policy timeout to keep test fast
    subprocess_policy.max_timeout_seconds = 1
    result = run_sandboxed(["sleep", "5"], policy=subprocess_policy, timeout=1)
    assert result.timed_out
    assert result.returncode == -1


def test_run_sandboxed_timeout_capped(subprocess_policy: SecurityPolicy) -> None:
    """Requested timeout is capped to policy.max_timeout_seconds."""
    subprocess_policy.max_timeout_seconds = 5
    # Request a very long timeout — it should be capped to 5s by policy
    # We verify the command still runs (it completes well within 5s)
    result = run_sandboxed(["echo", "capped"], policy=subprocess_policy, timeout=9999)
    assert result.returncode == 0
    assert "capped" in result.stdout


def test_run_sandboxed_env_filtering(subprocess_policy: SecurityPolicy) -> None:
    """Sensitive env vars are removed before passing to subprocess."""
    env = {
        "MY_API_KEY": "super-secret",
        "SECRET_TOKEN": "token123",
        "PASSWORD": "pass",
        "SAFE_VAR": "hello",
    }
    # Print all env vars and check output
    result = run_sandboxed(
        ["env"],
        policy=subprocess_policy,
        env=env,
    )
    assert result.returncode == 0
    assert "MY_API_KEY" not in result.stdout
    assert "SECRET_TOKEN" not in result.stdout
    assert "PASSWORD" not in result.stdout
    assert "SAFE_VAR" in result.stdout


def test_run_sandboxed_cwd_validation() -> None:
    """CWD is validated against policy path rules."""
    policy = SecurityPolicy(
        allow_subprocess=True,
        allowed_paths=["/tmp/*"],
        denied_paths=["/tmp/denied/*"],
    )
    with pytest.raises(PolicyViolation) as exc_info:
        run_sandboxed(["echo", "hi"], policy=policy, cwd="/tmp/denied/subdir")
    assert exc_info.value.action == "file_access"


def test_run_sandboxed_cwd_allowed(subprocess_policy: SecurityPolicy, tmp_path: pytest.TempPathFactory) -> None:
    """CWD within allowed paths succeeds."""
    policy = SecurityPolicy(
        allow_subprocess=True,
        allowed_paths=["/tmp/*", str(tmp_path) + "/*", str(tmp_path)],
    )
    result = run_sandboxed(["pwd"], policy=policy, cwd=str(tmp_path))
    assert result.returncode == 0


def test_run_sandboxed_stderr_captured(subprocess_policy: SecurityPolicy) -> None:
    result = run_sandboxed(["ls", "/nonexistent_path_xyz"], policy=subprocess_policy)
    assert result.returncode != 0
    assert result.stderr  # stderr should contain error message


def test_run_sandboxed_no_env_passes_none(subprocess_policy: SecurityPolicy) -> None:
    """When env=None, subprocess runs with inherited environment (filtered)."""
    result = run_sandboxed(["echo", "no-env"], policy=subprocess_policy, env=None)
    assert result.returncode == 0
    assert "no-env" in result.stdout


def test_run_sandboxed_result_dataclass() -> None:
    policy = SecurityPolicy(allow_subprocess=True, max_timeout_seconds=5)
    result = run_sandboxed(["echo", "test"], policy=policy)
    assert hasattr(result, "returncode")
    assert hasattr(result, "stdout")
    assert hasattr(result, "stderr")
    assert hasattr(result, "timed_out")
    assert result.timed_out is False

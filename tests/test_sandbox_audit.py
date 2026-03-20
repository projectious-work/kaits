"""Tests for kaits.sandbox.audit — log_tool_execution and log_policy_violation (BACK-073)."""

import pytest

from kaits.db import init_db
from kaits.event_log import EVENT_SANDBOX_ALLOWED, EVENT_SANDBOX_DENIED, load_recent_events
from kaits.sandbox.audit import log_policy_violation, log_tool_execution
from kaits.sandbox.policy import PolicyViolation


@pytest.fixture
def db_path(tmp_path: pytest.TempPathFactory) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def test_log_tool_execution(db_path: str) -> None:
    event = log_tool_execution(
        tool_name="read_file",
        agent_name="dev-agent",
        args={"path": "/tmp/file.txt"},
        result={"content": "hello"},
        db_path=db_path,
    )
    assert event.id is not None
    assert event.event_type == EVENT_SANDBOX_ALLOWED
    assert event.agent_id == "dev-agent"
    assert event.payload["tool"] == "read_file"


def test_log_policy_violation(db_path: str) -> None:
    violation = PolicyViolation("file_access", "path '/etc/passwd' is denied")
    event = log_policy_violation(
        tool_name="read_file",
        agent_name="rogue-agent",
        violation=violation,
        db_path=db_path,
    )
    assert event.id is not None
    assert event.event_type == EVENT_SANDBOX_DENIED
    assert event.agent_id == "rogue-agent"
    assert event.payload["action"] == "file_access"
    assert event.payload["tool"] == "read_file"


def test_log_events_stored_correctly(db_path: str) -> None:
    log_tool_execution("search", "agent-a", {"query": "test"}, {"hits": []}, db_path=db_path)
    violation = PolicyViolation("tool_use", "tool not allowed")
    log_policy_violation("rm_rf", "agent-b", violation, db_path=db_path)

    events = load_recent_events(limit=10, db_path=db_path)
    event_types = {e.event_type for e in events}
    assert EVENT_SANDBOX_ALLOWED in event_types
    assert EVENT_SANDBOX_DENIED in event_types


def test_log_tool_execution_payload_contains_args(db_path: str) -> None:
    args = {"path": "/tmp/data.json", "mode": "r"}
    result = {"status": "ok", "size": 42}
    event = log_tool_execution("read_file", "agent-x", args, result, db_path=db_path)
    assert event.payload["args"] == args
    assert event.payload["result"] == result


def test_log_policy_violation_payload_detail(db_path: str) -> None:
    violation = PolicyViolation("network_access", "domain not allowed")
    event = log_policy_violation("web_fetch", "agent-x", violation, db_path=db_path)
    assert event.payload["detail"] == "domain not allowed"
    assert event.payload["action"] == "network_access"

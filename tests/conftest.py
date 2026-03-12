"""Shared test fixtures."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from kaits.agents import AgentDefinition


@pytest.fixture
def sample_agent_def() -> AgentDefinition:
    """A valid AgentDefinition for testing."""
    return AgentDefinition(
        name="assistant",
        role="General Assistant",
        level="junior",
        xp=0,
        goal="Help the user.",
        skills=["general_knowledge", "conversation"],
        system_prompt="You are a helpful assistant.",
        model_provider="anthropic",
        model_name="claude-haiku-4-5-20251001",
        tools=["web_search"],
        autonomy="supervised",
    )


@pytest.fixture
def tmp_agents_dir(tmp_path: Path) -> Path:
    """A temp directory with minimal agent YAML files."""
    (tmp_path / "assistant.yaml").write_text(
        """\
name: test-assistant
role: Test Assistant
goal: Help with tests.
skills:
  - testing
system_prompt: You are a test assistant.
model:
  provider: anthropic
  model: claude-haiku-4-5-20251001
tools: []
autonomy: supervised
"""
    )
    (tmp_path / "researcher.yaml").write_text(
        """\
name: test-researcher
role: Researcher
level: mid
xp: 100
goal: Research things.
skills:
  - analysis
"""
    )
    return tmp_path


@pytest.fixture
def mock_anthropic_stream(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Patch anthropic.AsyncAnthropic to return a fake streaming response.

    Returns a list of chunks that will be streamed. Modify before calling
    send_message to control the response content.
    """
    chunks: list[str] = ["Hello", " from", " the", " agent"]

    class FakeTextStream:
        def __init__(self):
            self._chunks = list(chunks)

        def __aiter__(self):
            return self

        async def __anext__(self):
            if not self._chunks:
                raise StopAsyncIteration
            return self._chunks.pop(0)

    class FakeStreamContext:
        async def __aenter__(self):
            self.text_stream = FakeTextStream()
            return self

        async def __aexit__(self, *args):
            pass

    mock_client = MagicMock()
    mock_client.messages.stream = MagicMock(return_value=FakeStreamContext())

    mock_cls = MagicMock(return_value=mock_client)
    monkeypatch.setattr("kaits.state.chat.anthropic.AsyncAnthropic", mock_cls)

    return {"chunks": chunks, "client_mock": mock_cls, "stream_mock": mock_client.messages.stream}

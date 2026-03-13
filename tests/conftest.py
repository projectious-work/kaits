"""Shared test fixtures."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from kaits.agents import AgentDefinition
from kaits.providers import Provider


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
        model_base_url=None,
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
    """Patch get_provider to return a fake streaming provider.

    The fake provider yields a fixed list of text chunks. Tests that need to
    control the exact chunks can mutate ``result["chunks"]`` before calling
    ``send_message``.
    """
    chunks: list[str] = ["Hello", " from", " the", " agent"]

    class FakeProvider(Provider):
        async def stream(  # type: ignore[override]
            self,
            *,
            model: str,
            system: str,
            messages: list[dict[str, str]],
            max_tokens: int = 4096,
        ) -> AsyncIterator[str]:
            for chunk in list(chunks):
                yield chunk

    fake_provider = FakeProvider()
    monkeypatch.setattr("kaits.state.chat.get_provider", lambda *args, **kwargs: fake_provider)

    return {"chunks": chunks, "provider": fake_provider}

"""Shared test fixtures."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest

from kaits.agents import AgentDefinition
from kaits.providers import Provider


def make_agent(**overrides: Any) -> AgentDefinition:
    """Create a minimal AgentDefinition with optional field overrides."""
    defaults: dict[str, Any] = {"name": "test-agent", "role": "Tester", "goal": "Test things."}
    defaults.update(overrides)
    return AgentDefinition(**defaults)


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

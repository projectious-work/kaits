"""Tests for tool-use trace feature (BACK-063)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from kaits.agents import AgentDefinition
from kaits.providers import Provider, StreamEvent
from kaits.state.chat import ChatState

# ---------------------------------------------------------------------------
# Fake providers
# ---------------------------------------------------------------------------


class _ToolUseProvider(Provider):
    """A fake provider that yields text + tool-use events."""

    async def stream(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        yield "Result: done"

    async def stream_with_tools(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamEvent]:
        yield StreamEvent(type="tool_use_start", tool_name="bash", tool_id="tool_1")
        yield StreamEvent(type="tool_input_delta", tool_input='{"command": "ls"}')
        yield StreamEvent(type="tool_use_end")
        yield StreamEvent(type="text", text="Here are the files.")


class _TextOnlyProvider(Provider):
    """A fake provider with no tool use — default stream_with_tools wraps stream()."""

    async def stream(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        yield "Just text"


class _LongInputProvider(Provider):
    """A fake provider whose tool input exceeds 200 characters."""

    async def stream(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        yield "done"

    async def stream_with_tools(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamEvent]:
        yield StreamEvent(type="tool_use_start", tool_name="write", tool_id="t1")
        yield StreamEvent(type="tool_input_delta", tool_input="x" * 300)
        yield StreamEvent(type="tool_use_end")
        yield StreamEvent(type="text", text="wrote it")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_state(
    agents: dict[str, AgentDefinition] | None = None,
    db_path: str = ":memory:",
) -> ChatState:
    """Create a ChatState with pre-loaded agents (bypasses YAML loading)."""
    state = ChatState()  # type: ignore[call-arg]
    state._db_path = db_path
    if agents:
        state._agents = agents
    return state


def _default_agents() -> dict[str, AgentDefinition]:
    """Return a minimal agent dict for testing."""
    return {
        "assistant": AgentDefinition(
            name="assistant",
            role="General Assistant",
            level="junior",
            xp=0,
            goal="Help.",
            skills=["general"],
            system_prompt="You are helpful.",
            model_provider="anthropic",
            model_name="claude-haiku-4-5-20251001",
            tools=[],
            autonomy="supervised",
        ),
    }


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _mock_save(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub out all DB writes so tests stay in-memory."""
    monkeypatch.setattr("kaits.state.chat.save_message", lambda *a, **kw: None)
    monkeypatch.setattr("kaits.state.chat.save_agent", lambda *a, **kw: None)


# ---------------------------------------------------------------------------
# StreamEvent unit tests
# ---------------------------------------------------------------------------


class TestStreamEvent:
    def test_text_event(self) -> None:
        e = StreamEvent(type="text", text="hello")
        assert e.type == "text"
        assert e.text == "hello"

    def test_tool_use_event(self) -> None:
        e = StreamEvent(type="tool_use_start", tool_name="bash", tool_id="t1")
        assert e.tool_name == "bash"
        assert e.tool_id == "t1"

    def test_default_fields(self) -> None:
        e = StreamEvent(type="text")
        assert e.text == ""
        assert e.tool_name == ""
        assert e.tool_id == ""
        assert e.tool_input == ""

    def test_tool_input_delta_event(self) -> None:
        e = StreamEvent(type="tool_input_delta", tool_input='{"key": "val"}')
        assert e.tool_input == '{"key": "val"}'


# ---------------------------------------------------------------------------
# Provider.stream_with_tools tests
# ---------------------------------------------------------------------------


class TestProviderStreamWithTools:
    async def test_tool_provider_yields_events(self) -> None:
        provider = _ToolUseProvider()
        events: list[StreamEvent] = []
        async for event in provider.stream_with_tools(model="test", system="test", messages=[]):
            events.append(event)
        assert len(events) == 4
        assert events[0].type == "tool_use_start"
        assert events[0].tool_name == "bash"
        assert events[1].type == "tool_input_delta"
        assert events[1].tool_input == '{"command": "ls"}'
        assert events[2].type == "tool_use_end"
        assert events[3].type == "text"
        assert events[3].text == "Here are the files."

    async def test_text_only_provider_wraps_to_events(self) -> None:
        """Default stream_with_tools wraps stream() yielding text-only events."""
        provider = _TextOnlyProvider()
        events: list[StreamEvent] = []
        async for event in provider.stream_with_tools(model="test", system="test", messages=[]):
            events.append(event)
        assert len(events) == 1
        assert events[0].type == "text"
        assert events[0].text == "Just text"

    async def test_text_only_provider_no_tool_events(self) -> None:
        provider = _TextOnlyProvider()
        events: list[StreamEvent] = []
        async for event in provider.stream_with_tools(model="test", system="test", messages=[]):
            events.append(event)
        types = {e.type for e in events}
        assert "tool_use_start" not in types
        assert "tool_use_end" not in types


# ---------------------------------------------------------------------------
# ChatState tool traces tests
# ---------------------------------------------------------------------------


class TestChatStateToolTraces:
    async def test_tool_traces_captured(self, monkeypatch: pytest.MonkeyPatch) -> None:
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _ToolUseProvider())
        async for _ in state.send_message({"message": "run ls"}):
            pass
        traces = state.tool_traces.get("assistant", [])
        tool_calls = [t for t in traces if t]
        assert len(tool_calls) >= 1
        assert tool_calls[-1][0]["name"] == "bash"
        assert '"command"' in tool_calls[-1][0]["input"]

    async def test_no_traces_for_text_only(self, monkeypatch: pytest.MonkeyPatch) -> None:
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _TextOnlyProvider())
        async for _ in state.send_message({"message": "hello"}):
            pass
        traces = state.tool_traces.get("assistant", [])
        assert all(t == [] for t in traces) if traces else True

    async def test_text_content_from_tool_provider(self, monkeypatch: pytest.MonkeyPatch) -> None:
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _ToolUseProvider())
        async for _ in state.send_message({"message": "do it"}):
            pass
        msgs = state.histories["assistant"]
        assert msgs[-1]["content"] == "Here are the files."

    async def test_messages_with_traces_includes_count(self, monkeypatch: pytest.MonkeyPatch) -> None:
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _ToolUseProvider())
        async for _ in state.send_message({"message": "run it"}):
            pass
        mwt = state.messages_with_traces
        assistant_msgs = [m for m in mwt if m["role"] == "assistant"]
        assert assistant_msgs[-1]["trace_count"] == "1"
        assert "bash" in assistant_msgs[-1]["trace_summary"]

    async def test_messages_with_traces_zero_for_user(self, monkeypatch: pytest.MonkeyPatch) -> None:
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _ToolUseProvider())
        async for _ in state.send_message({"message": "hello"}):
            pass
        mwt = state.messages_with_traces
        user_msgs = [m for m in mwt if m["role"] == "user"]
        assert all(m["trace_count"] == "0" for m in user_msgs)

    def test_current_tool_traces_empty_initially(self) -> None:
        state = _make_state(_default_agents())
        assert state.current_tool_traces == []

    async def test_tool_input_truncated(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Tool input longer than 200 chars should be truncated to 200."""
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _LongInputProvider())
        async for _ in state.send_message({"message": "write"}):
            pass
        traces = state.tool_traces.get("assistant", [])
        tool_calls = [t for t in traces if t]
        assert len(tool_calls[-1][0]["input"]) <= 200

    async def test_msg_index_in_messages_with_traces(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Each message in messages_with_traces should carry its list index."""
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _TextOnlyProvider())
        async for _ in state.send_message({"message": "first"}):
            pass
        async for _ in state.send_message({"message": "second"}):
            pass
        mwt = state.messages_with_traces
        for i, m in enumerate(mwt):
            assert m["msg_index"] == str(i)

    async def test_multiple_tool_calls_counted(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A provider making two tool calls should produce trace_count == '2'."""

        class _TwoToolProvider(Provider):
            async def stream(self, **kw: object) -> AsyncIterator[str]:  # type: ignore[override]
                yield "done"

            async def stream_with_tools(self, **kw: object) -> AsyncIterator[StreamEvent]:  # type: ignore[override]
                for name in ("read_file", "write_file"):
                    yield StreamEvent(type="tool_use_start", tool_name=name, tool_id=name)
                    yield StreamEvent(type="tool_input_delta", tool_input='{"path": "/tmp/x"}')
                    yield StreamEvent(type="tool_use_end")
                yield StreamEvent(type="text", text="all done")

        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *a, **kw: _TwoToolProvider())
        async for _ in state.send_message({"message": "do both"}):
            pass
        mwt = state.messages_with_traces
        assistant_msgs = [m for m in mwt if m["role"] == "assistant"]
        assert assistant_msgs[-1]["trace_count"] == "2"
        assert "read_file" in assistant_msgs[-1]["trace_summary"]
        assert "write_file" in assistant_msgs[-1]["trace_summary"]

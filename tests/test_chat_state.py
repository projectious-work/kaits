"""Tests for ChatState logic."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from kaits.agents import AgentDefinition
from kaits.db import init_db, load_histories
from kaits.providers import Provider, ProviderError
from kaits.state.chat import ChatState


class _ErrorProvider(Provider):
    """A provider that always raises ProviderError. Shared across tests."""

    async def stream(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        raise ProviderError("Rate limited")
        yield  # make it an async generator


def _make_state(agents: dict[str, AgentDefinition] | None = None, db_path: str = ":memory:") -> ChatState:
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
            goal="Help the user.",
            skills=["general_knowledge"],
            system_prompt="You are helpful.",
            model_provider="anthropic",
            model_name="claude-haiku-4-5-20251001",
            model_base_url=None,
            tools=[],
            autonomy="supervised",
        ),
        "researcher": AgentDefinition(
            name="researcher",
            role="Researcher",
            level="mid",
            xp=100,
            goal="Research things.",
            skills=["analysis"],
            system_prompt="You research.",
            model_provider="anthropic",
            model_name="claude-haiku-4-5-20251001",
            model_base_url=None,
            tools=[],
            autonomy="supervised",
        ),
    }


class TestSelectAgent:
    def test_select_agent_updates_current(self):
        state = _make_state(_default_agents())
        assert state.current_agent == "assistant"
        state.select_agent("researcher")
        assert state.current_agent == "researcher"

    def test_messages_empty_for_new_agent(self):
        state = _make_state(_default_agents())
        assert state.messages == []

    def test_messages_isolated_per_agent(self):
        state = _make_state(_default_agents())
        state.histories["assistant"] = [{"role": "user", "content": "hi"}]
        state.histories["researcher"] = [{"role": "user", "content": "hello"}]
        assert len(state.messages) == 1
        assert state.messages[0]["content"] == "hi"
        state.select_agent("researcher")
        assert state.messages[0]["content"] == "hello"


class TestAgentsList:
    def test_returns_serialisable_dicts(self):
        state = _make_state(_default_agents())
        agents = state.agents_list
        assert len(agents) == 2
        for a in agents:
            assert "name" in a
            assert "initials" in a
            assert "role" in a
            assert "level" in a
            assert "xp" in a
            assert "goal" in a
            assert "skills" in a
            assert "status" in a

    def test_initials_are_two_chars_uppercase(self):
        state = _make_state(_default_agents())
        for a in state.agents_list:
            assert len(a["initials"]) == 2
            assert a["initials"] == a["initials"].upper()

    def test_xp_is_string(self):
        state = _make_state(_default_agents())
        for a in state.agents_list:
            assert isinstance(a["xp"], str)


class TestCurrentAgentDef:
    def test_returns_current_agent_dict(self):
        state = _make_state(_default_agents())
        d = state.current_agent_def
        assert d["name"] == "assistant"
        assert d["role"] == "General Assistant"

    def test_unknown_agent_fallback(self):
        state = _make_state(_default_agents())
        state.current_agent = "nonexistent"
        d = state.current_agent_def
        assert d["name"] == "unknown"
        assert d["initials"] == "??"


@pytest.fixture(autouse=True)
def _mock_save_message(monkeypatch: pytest.MonkeyPatch) -> None:
    """Disable DB writes in all tests by default (no real DB in unit tests)."""
    monkeypatch.setattr("kaits.state.chat.save_message", lambda *args, **kwargs: None)


class TestSendMessage:
    async def test_empty_message_ignored(self):
        state = _make_state(_default_agents())
        # send_message is always an async generator (due to yield in body)
        async for _ in state.send_message({"message": ""}):
            pass
        assert state.histories == {}

    async def test_whitespace_only_ignored(self):
        state = _make_state(_default_agents())
        async for _ in state.send_message({"message": "   "}):
            pass
        assert state.histories == {}

    async def test_while_processing_ignored(self):
        state = _make_state(_default_agents())
        state.processing = True
        async for _ in state.send_message({"message": "hello"}):
            pass
        assert state.histories == {}

    async def test_unknown_agent_ignored(self):
        state = _make_state(_default_agents())
        state.current_agent = "nonexistent"
        # This is a generator because it passes the initial checks
        # but returns before streaming when agent is None
        gen = state.send_message({"message": "hello"})
        if gen is not None:
            async for _ in gen:
                pass
        # No history should be created for the nonexistent agent
        assert "nonexistent" not in state.histories

    async def test_appends_user_and_assistant(self, mock_anthropic_stream):
        state = _make_state(_default_agents())
        gen = state.send_message({"message": "hello"})
        async for _ in gen:
            pass
        msgs = state.histories["assistant"]
        assert len(msgs) == 2
        assert msgs[0] == {"role": "user", "content": "hello"}
        assert msgs[1]["role"] == "assistant"
        assert msgs[1]["content"] == "Hello from the agent"

    async def test_processing_flag_lifecycle(self, mock_anthropic_stream):
        state = _make_state(_default_agents())
        assert state.processing is False
        gen = state.send_message({"message": "hello"})
        # First yield sets processing=True
        await gen.__anext__()
        assert state.processing is True
        # Drain remaining yields
        async for _ in gen:
            pass
        assert state.processing is False

    async def test_streams_chunks_incrementally(self, mock_anthropic_stream):
        state = _make_state(_default_agents())
        gen = state.send_message({"message": "hello"})
        contents = []
        async for _ in gen:
            if state.histories.get("assistant") and len(state.histories["assistant"]) == 2:
                contents.append(state.histories["assistant"][-1]["content"])
        # Content should grow incrementally
        assert len(contents) >= 2
        assert contents[-1] == "Hello from the agent"

    async def test_api_error_handled(self, monkeypatch):
        state = _make_state(_default_agents())
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *args, **kwargs: _ErrorProvider())

        gen = state.send_message({"message": "hello"})
        async for _ in gen:
            pass

        msgs = state.histories["assistant"]
        assert "Error:" in msgs[-1]["content"]
        assert state.processing is False


class TestOnLoad:
    async def test_loads_persisted_histories(self, tmp_path: pytest.TempPathFactory) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        from kaits.db import save_message as real_save

        real_save("assistant", "user", "persisted msg", db)
        real_save("assistant", "assistant", "persisted reply", db)

        state = _make_state(_default_agents(), db_path=db)
        await state.on_load()

        assert len(state.histories["assistant"]) == 2
        assert state.histories["assistant"][0]["content"] == "persisted msg"
        assert state.histories["assistant"][1]["content"] == "persisted reply"

    async def test_empty_db_gives_empty_histories(self, tmp_path: pytest.TempPathFactory) -> None:
        db: str = str(tmp_path / "test.db")
        state = _make_state(_default_agents(), db_path=db)
        await state.on_load()
        assert state.histories == {}


class TestVoice:
    def test_toggle_voice(self):
        state = _make_state(_default_agents())
        assert state.voice_enabled is False
        state.toggle_voice()
        assert state.voice_enabled is True
        state.toggle_voice()
        assert state.voice_enabled is False

    def test_start_listening_sets_flag(self):
        state = _make_state(_default_agents())
        assert state.is_listening is False
        result = state.start_listening()
        assert state.is_listening is True
        # Returns an EventSpec (rx.call_script)
        assert result is not None

    async def test_handle_voice_input_empty_transcript(self):
        state = _make_state(_default_agents())
        state.is_listening = True
        async for _ in state.handle_voice_input(""):
            pass
        assert state.is_listening is False
        assert state.histories == {}

    async def test_handle_voice_input_none_transcript(self):
        state = _make_state(_default_agents())
        state.is_listening = True
        async for _ in state.handle_voice_input(None):
            pass
        assert state.is_listening is False
        assert state.histories == {}

    async def test_handle_voice_input_sends_message(self, mock_anthropic_stream):
        state = _make_state(_default_agents())
        state.is_listening = True
        async for _ in state.handle_voice_input("hello from voice"):
            pass
        assert state.is_listening is False
        msgs = state.histories["assistant"]
        assert len(msgs) == 2
        assert msgs[0] == {"role": "user", "content": "hello from voice"}
        assert msgs[1]["role"] == "assistant"
        assert msgs[1]["content"] == "Hello from the agent"


class TestSendMessagePersistence:
    async def test_persists_user_and_assistant_messages(
        self, mock_anthropic_stream, monkeypatch: pytest.MonkeyPatch, tmp_path: pytest.TempPathFactory
    ) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        # Re-enable real save_message for this test
        from kaits.db import save_message as real_save

        monkeypatch.setattr("kaits.state.chat.save_message", real_save)

        state = _make_state(_default_agents(), db_path=db)
        async for _ in state.send_message({"message": "hello"}):
            pass

        histories = load_histories(db)
        assert len(histories["assistant"]) == 2
        assert histories["assistant"][0] == {"role": "user", "content": "hello"}
        assert histories["assistant"][1] == {"role": "assistant", "content": "Hello from the agent"}

    async def test_persists_error_message_on_api_error(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: pytest.TempPathFactory
    ) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        from kaits.db import save_message as real_save

        monkeypatch.setattr("kaits.state.chat.save_message", real_save)
        monkeypatch.setattr("kaits.state.chat.get_provider", lambda *args, **kwargs: _ErrorProvider())

        state = _make_state(_default_agents(), db_path=db)
        async for _ in state.send_message({"message": "hello"}):
            pass

        histories = load_histories(db)
        assert len(histories["assistant"]) == 2
        assert "Error:" in histories["assistant"][1]["content"]


class TestAgentUIDict:
    def test_includes_xp_progress_fields(self):
        state = _make_state(_default_agents())
        agents = state.agents_list
        for a in agents:
            assert "xp_progress" in a
            assert "xp_target" in a
            assert "autonomy" in a

    def test_xp_progress_is_percentage_string(self):
        state = _make_state(_default_agents())
        for a in state.agents_list:
            progress = int(a["xp_progress"])
            assert 0 <= progress <= 100

    def test_includes_personality_fields(self):
        state = _make_state(_default_agents())
        for a in state.agents_list:
            assert "traits" in a
            assert "dispositions" in a
            assert "guidelines" in a

    def test_dynamic_status_active_when_processing(self):
        state = _make_state(_default_agents())
        state.processing = True
        state.current_agent = "assistant"
        agents = {a["name"]: a for a in state.agents_list}
        assert agents["assistant"]["status"] == "active"
        assert agents["researcher"]["status"] == "idle"

    def test_dynamic_status_idle_when_not_processing(self):
        state = _make_state(_default_agents())
        state.processing = False
        agents = {a["name"]: a for a in state.agents_list}
        assert agents["assistant"]["status"] == "idle"
        assert agents["researcher"]["status"] == "idle"


class TestPromotionToast:
    def test_promotion_toast_initially_empty(self):
        state = _make_state(_default_agents())
        assert state.promotion_toast == ""

    def test_dismiss_promotion_clears_toast(self):
        state = _make_state(_default_agents())
        state.promotion_toast = "assistant promoted to mid!"
        state.dismiss_promotion()
        assert state.promotion_toast == ""

    async def test_promotion_sets_toast(self, mock_anthropic_stream, monkeypatch):
        """When an agent earns enough XP for promotion, the toast is set."""
        agents = _default_agents()
        # Set assistant to just below mid threshold (100 XP), so 5 XP pushes it over
        agents["assistant"].xp = 96
        state = _make_state(agents)
        monkeypatch.setattr("kaits.state.chat.save_agent", lambda *args, **kwargs: None)

        async for _ in state.send_message({"message": "hello"}):
            pass

        assert "promoted" in state.promotion_toast
        assert "mid" in state.promotion_toast


class TestPartySummary:
    def test_party_summary_counts_agents(self):
        state = _make_state(_default_agents())
        ps = state.party_summary
        assert ps["count"] == "2"

    def test_party_summary_totals_xp(self):
        state = _make_state(_default_agents())
        ps = state.party_summary
        # assistant=0 + researcher=100
        assert ps["total_xp"] == "100"

    def test_party_summary_top_level(self):
        state = _make_state(_default_agents())
        ps = state.party_summary
        assert ps["top_level"] == "mid"

    def test_party_summary_empty(self):
        state = _make_state({})
        ps = state.party_summary
        assert ps["count"] == "0"

    def test_party_summary_level_counts(self):
        state = _make_state(_default_agents())
        ps = state.party_summary
        assert ps["juniors"] == "1"
        assert ps["mids"] == "1"


class TestSidebarCollapse:
    def test_sidebar_initially_expanded(self):
        state = _make_state(_default_agents())
        assert state.sidebar_collapsed is False

    def test_toggle_sidebar(self):
        state = _make_state(_default_agents())
        state.toggle_sidebar()
        assert state.sidebar_collapsed is True
        state.toggle_sidebar()
        assert state.sidebar_collapsed is False


class TestUIDict:
    def test_includes_model_and_tools(self):
        state = _make_state(_default_agents())
        agents = state.agents_list
        for a in agents:
            assert "model" in a
            assert "tool_count" in a
            assert "max_tools" in a

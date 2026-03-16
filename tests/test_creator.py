"""Tests for the character creator wizard state."""

from __future__ import annotations

import pytest

from kaits.db import init_db, load_agent_by_name
from kaits.state.creator import STEPS, CreatorState


def _make_creator(db_path: str = ":memory:") -> CreatorState:
    """Create a CreatorState for testing."""
    state = CreatorState()  # type: ignore[call-arg]
    state._db_path = db_path
    return state


class TestWizardNavigation:
    def test_initial_step_is_zero(self):
        state = _make_creator()
        assert state.step_index == 0
        assert state.current_step == "identity"

    def test_open_resets_state(self):
        state = _make_creator()
        state.agent_name = "leftover"
        state.step_index = 2
        state.open_creator()
        assert state.show_creator is True
        assert state.step_index == 0
        assert state.agent_name == ""

    def test_close_hides_dialog(self):
        state = _make_creator()
        state.show_creator = True
        state.close_creator()
        assert state.show_creator is False

    def test_next_step_validates_identity(self):
        state = _make_creator()
        state.open_creator()
        state.next_step()  # should fail — no name/role/goal
        assert state.step_index == 0
        assert len(state.errors) == 3

    def test_next_step_advances_on_valid_identity(self):
        state = _make_creator()
        state.open_creator()
        state.agent_name = "bot"
        state.agent_role = "Bot"
        state.agent_goal = "Be a bot."
        state.next_step()
        assert state.step_index == 1
        assert state.errors == []

    def test_prev_step_goes_back(self):
        state = _make_creator()
        state.open_creator()
        state.agent_name = "bot"
        state.agent_role = "Bot"
        state.agent_goal = "G"
        state.next_step()
        assert state.step_index == 1
        state.prev_step()
        assert state.step_index == 0

    def test_prev_step_does_nothing_at_zero(self):
        state = _make_creator()
        state.open_creator()
        state.prev_step()
        assert state.step_index == 0

    def test_cannot_advance_past_final_step(self):
        state = _make_creator()
        state.step_index = len(STEPS) - 1
        state.next_step()
        assert state.step_index == len(STEPS) - 1

    def test_step_label(self):
        state = _make_creator()
        state.step_index = 0
        assert state.step_label == "Step 1 of 4"
        state.step_index = 3
        assert state.step_label == "Step 4 of 4"

    def test_can_go_back(self):
        state = _make_creator()
        assert state.can_go_back is False
        state.step_index = 1
        assert state.can_go_back is True

    def test_is_final_step(self):
        state = _make_creator()
        assert state.is_final_step is False
        state.step_index = len(STEPS) - 1
        assert state.is_final_step is True


class TestBuildAgent:
    def test_name_normalised(self):
        state = _make_creator()
        state.agent_name = "  My Cool Agent  "
        state.agent_role = "R"
        state.agent_goal = "G"
        agent = state._build_agent()
        assert agent.name == "my-cool-agent"

    def test_comma_list_parsing(self):
        state = _make_creator()
        state.agent_name = "x"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_skills = "research, analysis, , coding"
        state.agent_tools = "web_search"
        agent = state._build_agent()
        assert agent.skills == ["research", "analysis", "coding"]
        assert agent.tools == ["web_search"]

    def test_empty_base_url_becomes_none(self):
        state = _make_creator()
        state.agent_name = "x"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_model_base_url = "   "
        agent = state._build_agent()
        assert agent.model_base_url is None

    def test_personality_fields_preserved(self):
        state = _make_creator()
        state.agent_name = "x"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_traits = "calm, analytical"
        state.agent_dispositions = "cautious"
        state.agent_guidelines = "cite sources"
        agent = state._build_agent()
        assert agent.traits == "calm, analytical"
        assert agent.dispositions == "cautious"
        assert agent.guidelines == "cite sources"


class TestReviewSummary:
    def test_populated_fields(self):
        state = _make_creator()
        state.agent_name = "bot"
        state.agent_role = "Bot"
        state.agent_goal = "G"
        state.agent_traits = "calm"
        summary = state.review_summary
        assert summary["name"] == "bot"
        assert summary["traits"] == "calm"

    def test_empty_personality_shows_none(self):
        state = _make_creator()
        summary = state.review_summary
        assert summary["traits"] == "(none)"
        assert summary["dispositions"] == "(none)"
        assert summary["guidelines"] == "(none)"


class TestCreateAgent:
    @pytest.fixture(autouse=True)
    def _setup_db(self, tmp_path):
        self.db_path = str(tmp_path / "test.db")
        init_db(self.db_path)

    async def test_creates_agent_in_db(self):
        state = _make_creator(self.db_path)
        state.agent_name = "new-bot"
        state.agent_role = "Bot"
        state.agent_goal = "Test creation."
        await state.create_agent()
        assert state.errors == []
        assert state.created_agent_name == "new-bot"
        assert state.show_creator is False
        loaded = load_agent_by_name("new-bot", self.db_path)
        assert loaded is not None
        assert loaded.role == "Bot"

    async def test_validation_prevents_creation(self):
        state = _make_creator(self.db_path)
        state.agent_name = ""
        state.agent_role = ""
        state.agent_goal = ""
        await state.create_agent()
        assert len(state.errors) > 0
        assert state.show_creator is not False or state.created_agent_name == ""

    async def test_personality_persists(self):
        state = _make_creator(self.db_path)
        state.agent_name = "persona-bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_traits = "warm, witty"
        state.agent_dispositions = "bold"
        state.agent_guidelines = "no jargon"
        await state.create_agent()
        loaded = load_agent_by_name("persona-bot", self.db_path)
        assert loaded is not None
        assert loaded.traits == "warm, witty"
        assert loaded.dispositions == "bold"
        assert loaded.guidelines == "no jargon"


class TestReviewSummarySystemPrompt:
    def test_system_prompt_in_review(self):
        state = _make_creator()
        state.agent_system_prompt = "Be helpful."
        summary = state.review_summary
        assert summary["system_prompt"] == "Be helpful."

    def test_empty_system_prompt_shows_none(self):
        state = _make_creator()
        summary = state.review_summary
        assert summary["system_prompt"] == "(none)"


class TestGateWarnings:
    def test_no_warnings_for_valid_junior(self):
        state = _make_creator()
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_autonomy = "supervised"
        state.agent_model_name = "claude-haiku-4-5-20251001"
        state.agent_tools = "a, b"
        assert state.gate_warnings == []

    def test_warns_on_autonomy_violation(self):
        state = _make_creator()
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_autonomy = "autonomous"
        warnings = state.gate_warnings
        assert any("autonomy" in w for w in warnings)

    def test_warns_on_model_violation(self):
        state = _make_creator()
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_model_name = "claude-opus-4-20250514"
        warnings = state.gate_warnings
        assert any("model" in w for w in warnings)

    def test_warns_on_too_many_tools(self):
        state = _make_creator()
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_tools = "a, b, c, d"
        warnings = state.gate_warnings
        assert any("tools" in w for w in warnings)


class TestEditingMode:
    def test_populate_from_agent(self):
        from tests.conftest import make_agent

        state = _make_creator()
        agent = make_agent(
            name="analyst",
            role="Data Analyst",
            goal="Analyse data.",
            level="mid",
            xp=150,
            traits="calm, precise",
            dispositions="cautious",
            guidelines="cite sources",
            model_provider="openai",
            model_name="gpt-4o",
            model_base_url="http://localhost:8000/v1",
            system_prompt="You analyse data.",
            autonomy="guided",
            skills=["analysis", "stats"],
            tools=["web_search"],
        )
        state._populate_from_agent(agent)

        assert state.agent_name == "analyst"
        assert state.agent_role == "Data Analyst"
        assert state.agent_goal == "Analyse data."
        assert state.agent_traits == "calm, precise"
        assert state.agent_dispositions == "cautious"
        assert state.agent_guidelines == "cite sources"
        assert state.agent_model_provider == "openai"
        assert state.agent_model_name == "gpt-4o"
        assert state.agent_model_base_url == "http://localhost:8000/v1"
        assert state.agent_system_prompt == "You analyse data."
        assert state.agent_autonomy == "guided"
        assert state.agent_skills == "analysis, stats"
        assert state.agent_tools == "web_search"
        assert state._editing_level == "mid"
        assert state._editing_xp == 150

    def test_build_agent_preserves_name_in_edit_mode(self):
        state = _make_creator()
        state.editing_mode = True
        state.editing_agent_name = "original-name"
        state.agent_name = "changed-name"
        state.agent_role = "R"
        state.agent_goal = "G"
        state._editing_level = "senior"
        state._editing_xp = 600
        agent = state._build_agent()
        assert agent.name == "original-name"
        assert agent.level == "senior"
        assert agent.xp == 600

    def test_build_agent_uses_form_name_in_create_mode(self):
        state = _make_creator()
        state.editing_mode = False
        state.agent_name = "New Bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        agent = state._build_agent()
        assert agent.name == "new-bot"
        assert agent.level == "junior"
        assert agent.xp == 0

    def test_open_creator_resets_editing_mode(self):
        state = _make_creator()
        state.editing_mode = True
        state.editing_agent_name = "old"
        state.open_creator()
        assert state.editing_mode is False
        assert state.editing_agent_name == ""

    def test_creator_title_create_mode(self):
        state = _make_creator()
        state.editing_mode = False
        assert state.creator_title == "Create New Agent"

    def test_creator_title_edit_mode(self):
        state = _make_creator()
        state.editing_mode = True
        state.editing_agent_name = "analyst"
        assert state.creator_title == "Edit Agent: analyst"

    def test_save_button_label_create(self):
        state = _make_creator()
        state.editing_mode = False
        assert state.save_button_label == "Create Agent"

    def test_save_button_label_edit(self):
        state = _make_creator()
        state.editing_mode = True
        assert state.save_button_label == "Save Changes"

    def test_name_readonly_in_edit_mode(self):
        state = _make_creator()
        state.editing_mode = True
        assert state.is_name_readonly is True
        state.editing_mode = False
        assert state.is_name_readonly is False

    async def test_edit_updates_db(self, tmp_path):
        """Editing an agent updates the existing DB row."""
        from tests.conftest import make_agent

        db = str(tmp_path / "test.db")
        init_db(db)

        # Create the original agent
        agent = make_agent(name="bot", role="Original", goal="G", level="mid", xp=100)
        from kaits.db import save_agent as db_save

        db_save(agent, db)

        # Edit via CreatorState
        state = _make_creator(db)
        state.editing_mode = True
        state.editing_agent_name = "bot"
        state._editing_level = "mid"
        state._editing_xp = 100
        state.agent_name = "bot"
        state.agent_role = "Updated Role"
        state.agent_goal = "Updated goal."
        await state.create_agent()

        assert state.errors == []
        loaded = load_agent_by_name("bot", db)
        assert loaded is not None
        assert loaded.role == "Updated Role"
        assert loaded.goal == "Updated goal."
        assert loaded.level == "mid"
        assert loaded.xp == 100


class TestGateEnforcement:
    @pytest.fixture(autouse=True)
    def _setup_db(self, tmp_path):
        self.db_path = str(tmp_path / "test.db")
        init_db(self.db_path)

    async def test_blocks_autonomous_for_junior(self):
        """Junior agents cannot be created with autonomous mode."""
        state = _make_creator(self.db_path)
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_autonomy = "autonomous"
        await state.create_agent()
        assert len(state.errors) > 0
        assert any("autonomy" in e for e in state.errors)

    async def test_blocks_opus_model_for_junior(self):
        """Junior agents cannot use Opus-class models."""
        state = _make_creator(self.db_path)
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_model_name = "claude-opus-4-20250514"
        await state.create_agent()
        assert len(state.errors) > 0
        assert any("model" in e for e in state.errors)

    async def test_blocks_too_many_tools_for_junior(self):
        """Junior agents cannot have more than 3 tools."""
        state = _make_creator(self.db_path)
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_tools = "a, b, c, d"
        await state.create_agent()
        assert len(state.errors) > 0
        assert any("tools" in e for e in state.errors)

    async def test_allows_valid_junior_config(self):
        """Valid junior config passes gate enforcement."""
        state = _make_creator(self.db_path)
        state.agent_name = "bot"
        state.agent_role = "R"
        state.agent_goal = "G"
        state.agent_autonomy = "supervised"
        state.agent_model_name = "claude-haiku-4-5-20251001"
        state.agent_tools = "a, b"
        await state.create_agent()
        assert state.errors == []
        assert state.created_agent_name == "bot"

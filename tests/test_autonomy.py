"""Tests for autonomy boundary enforcement."""

from __future__ import annotations

from tests.conftest import make_agent

from kaits.autonomy import build_system_prompt


class TestBuildSystemPrompt:
    def test_includes_base_system_prompt(self):
        agent = make_agent(system_prompt="You are helpful.")
        result = build_system_prompt(agent)
        assert "You are helpful." in result

    def test_supervised_instructions_injected(self):
        agent = make_agent(autonomy="supervised")
        result = build_system_prompt(agent)
        assert "[AUTONOMY: SUPERVISED]" in result
        assert "Ask for explicit approval" in result

    def test_guided_instructions_injected(self):
        agent = make_agent(autonomy="guided")
        result = build_system_prompt(agent)
        assert "[AUTONOMY: GUIDED]" in result
        assert "pause for approval" in result

    def test_autonomous_instructions_injected(self):
        agent = make_agent(autonomy="autonomous")
        result = build_system_prompt(agent)
        assert "[AUTONOMY: AUTONOMOUS]" in result
        assert "Execute tasks fully" in result

    def test_unknown_autonomy_defaults_to_supervised(self):
        agent = make_agent(autonomy="unknown")
        result = build_system_prompt(agent)
        assert "[AUTONOMY: SUPERVISED]" in result

    def test_personality_traits_included(self):
        agent = make_agent(traits="calm, analytical")
        result = build_system_prompt(agent)
        assert "[PERSONALITY]" in result
        assert "Traits: calm, analytical" in result

    def test_personality_dispositions_included(self):
        agent = make_agent(dispositions="cautious")
        result = build_system_prompt(agent)
        assert "Dispositions: cautious" in result

    def test_personality_guidelines_included(self):
        agent = make_agent(guidelines="cite sources")
        result = build_system_prompt(agent)
        assert "Guidelines: cite sources" in result

    def test_no_personality_section_when_empty(self):
        agent = make_agent(traits="", dispositions="", guidelines="")
        result = build_system_prompt(agent)
        assert "[PERSONALITY]" not in result

    def test_full_prompt_ordering(self):
        agent = make_agent(
            system_prompt="Base prompt.",
            traits="warm",
            autonomy="guided",
        )
        result = build_system_prompt(agent)
        # Base prompt comes first
        base_idx = result.index("Base prompt.")
        personality_idx = result.index("[PERSONALITY]")
        autonomy_idx = result.index("[AUTONOMY: GUIDED]")
        assert base_idx < personality_idx < autonomy_idx

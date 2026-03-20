"""Tests for the agent definition loader, validation, and export."""

from pathlib import Path

import yaml

from kaits.agents import (
    AgentDefinition,
    agent_to_yaml,
    load_agent,
    load_all_agents,
    parse_agent_yaml,
    validate_agent_data,
)


def test_load_agent_full_yaml(tmp_agents_dir: Path):
    """All YAML fields map correctly to AgentDefinition attributes."""
    agent = load_agent(tmp_agents_dir / "assistant.yaml")
    assert agent.name == "test-assistant"
    assert agent.role == "Test Assistant"
    assert agent.goal == "Help with tests."
    assert agent.skills == ["testing"]
    assert agent.system_prompt.strip() == "You are a test assistant."
    assert agent.model_provider == "anthropic"
    assert agent.model_name == "claude-haiku-4-5-20251001"
    assert agent.tools == []
    assert agent.autonomy == "supervised"


def test_load_agent_defaults(tmp_agents_dir: Path):
    """Missing optional fields get sensible defaults."""
    agent = load_agent(tmp_agents_dir / "researcher.yaml")
    assert agent.level == "mid"
    assert agent.xp == 100
    # These should use defaults
    assert agent.system_prompt == ""
    assert agent.model_provider == "anthropic"
    assert agent.model_name == "claude-haiku-4-5-20251001"
    assert agent.tools == []
    assert agent.autonomy == "supervised"


def test_load_agent_level_default(tmp_agents_dir: Path):
    """Level defaults to 'junior' when not specified."""
    agent = load_agent(tmp_agents_dir / "assistant.yaml")
    assert agent.level == "junior"


def test_load_all_agents_returns_dict_keyed_by_name(tmp_agents_dir: Path):
    """load_all_agents returns {name: AgentDefinition} for all .yaml files."""
    agents = load_all_agents(tmp_agents_dir)
    assert len(agents) == 2
    assert "test-assistant" in agents
    assert "test-researcher" in agents
    assert isinstance(agents["test-assistant"], AgentDefinition)


def test_load_all_agents_skips_non_yaml(tmp_agents_dir: Path):
    """Non-.yaml files in the directory are ignored."""
    (tmp_agents_dir / "README.md").write_text("# Agents")
    (tmp_agents_dir / "notes.txt").write_text("some notes")
    agents = load_all_agents(tmp_agents_dir)
    assert len(agents) == 2


def test_load_all_agents_empty_dir(tmp_path: Path):
    """Empty directory returns empty dict."""
    agents = load_all_agents(tmp_path)
    assert agents == {}


def test_load_real_agent_files():
    """Smoke test: load the actual agents/ directory."""
    agents_dir = Path(__file__).parent.parent / "kaits" / "data" / "agents"
    agents = load_all_agents(agents_dir)
    assert len(agents) == 3
    assert "assistant" in agents
    assert "pm" in agents
    assert "researcher" in agents
    for agent in agents.values():
        assert agent.name
        assert agent.role
        assert agent.goal


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


class TestValidateAgentData:
    def test_valid_data_no_errors(self):
        errors = validate_agent_data({"name": "a", "role": "R", "goal": "G"})
        assert errors == []

    def test_missing_required_fields(self):
        errors = validate_agent_data({})
        assert len(errors) == 3
        assert any("name" in e for e in errors)
        assert any("role" in e for e in errors)
        assert any("goal" in e for e in errors)

    def test_invalid_level(self):
        errors = validate_agent_data({"name": "a", "role": "R", "goal": "G", "level": "god"})
        assert any("level" in e for e in errors)

    def test_invalid_autonomy(self):
        errors = validate_agent_data({"name": "a", "role": "R", "goal": "G", "autonomy": "rogue"})
        assert any("autonomy" in e for e in errors)

    def test_negative_xp(self):
        errors = validate_agent_data({"name": "a", "role": "R", "goal": "G", "xp": -1})
        assert any("xp" in e for e in errors)


# ---------------------------------------------------------------------------
# YAML export / round-trip
# ---------------------------------------------------------------------------


class TestAgentToYaml:
    def test_round_trip(self):
        agent = AgentDefinition(name="bot", role="Bot", goal="Be a bot.")
        yaml_str = agent_to_yaml(agent)
        data = yaml.safe_load(yaml_str)
        restored = parse_agent_yaml(data)
        assert restored.name == agent.name
        assert restored.role == agent.role
        assert restored.goal == agent.goal
        assert restored.level == agent.level
        assert restored.model_provider == agent.model_provider

    def test_includes_personality_fields(self):
        agent = AgentDefinition(
            name="bot",
            role="Bot",
            goal="G",
            traits="calm",
            dispositions="careful",
            guidelines="be nice",
        )
        yaml_str = agent_to_yaml(agent)
        data = yaml.safe_load(yaml_str)
        assert data["traits"] == "calm"
        assert data["dispositions"] == "careful"
        assert data["guidelines"] == "be nice"

    def test_omits_empty_personality_fields(self):
        agent = AgentDefinition(name="bot", role="Bot", goal="G")
        yaml_str = agent_to_yaml(agent)
        data = yaml.safe_load(yaml_str)
        assert "traits" not in data
        assert "dispositions" not in data
        assert "guidelines" not in data

    def test_includes_base_url_when_set(self):
        agent = AgentDefinition(
            name="bot",
            role="Bot",
            goal="G",
            model_base_url="http://localhost:11434",
        )
        yaml_str = agent_to_yaml(agent)
        data = yaml.safe_load(yaml_str)
        assert data["model"]["base_url"] == "http://localhost:11434"

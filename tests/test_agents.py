"""Tests for the agent definition loader."""

from pathlib import Path

from kaits.agents import AgentDefinition, load_agent, load_all_agents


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
    agents_dir = Path(__file__).parent.parent / "agents"
    agents = load_all_agents(agents_dir)
    assert len(agents) == 3
    assert "assistant" in agents
    assert "pm" in agents
    assert "researcher" in agents
    for agent in agents.values():
        assert agent.name
        assert agent.role
        assert agent.goal

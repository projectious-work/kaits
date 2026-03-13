"""Tests for the SQLite persistence layer."""

from kaits.agents import AgentDefinition
from kaits.db import (
    delete_agent,
    init_db,
    load_agent_by_name,
    load_all_agents_from_db,
    load_histories,
    save_agent,
    save_message,
    seed_agents_from_yaml,
)


class TestInitDb:
    def test_creates_table_on_empty_db(self) -> None:
        """init_db creates the messages table in an empty database."""
        init_db(":memory:")  # should not raise

    def test_idempotent_on_second_call(self) -> None:
        """Calling init_db twice does not error."""
        init_db(":memory:")
        init_db(":memory:")


class TestSaveMessage:
    def test_saves_user_message(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_message("assistant", "user", "hello", db)
        histories = load_histories(db)
        assert len(histories["assistant"]) == 1
        assert histories["assistant"][0] == {"role": "user", "content": "hello"}

    def test_saves_assistant_message(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_message("assistant", "assistant", "hi there", db)
        histories = load_histories(db)
        assert histories["assistant"][0]["role"] == "assistant"
        assert histories["assistant"][0]["content"] == "hi there"

    def test_multiple_messages_different_agents(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_message("assistant", "user", "msg1", db)
        save_message("researcher", "user", "msg2", db)
        save_message("assistant", "assistant", "reply1", db)
        histories = load_histories(db)
        assert len(histories["assistant"]) == 2
        assert len(histories["researcher"]) == 1


class TestLoadHistories:
    def test_empty_db_returns_empty_dict(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        assert load_histories(db) == {}

    def test_messages_grouped_by_agent(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_message("a", "user", "x", db)
        save_message("b", "user", "y", db)
        histories = load_histories(db)
        assert "a" in histories
        assert "b" in histories
        assert len(histories["a"]) == 1
        assert len(histories["b"]) == 1

    def test_messages_ordered_by_insertion(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_message("agent", "user", "first", db)
        save_message("agent", "assistant", "second", db)
        save_message("agent", "user", "third", db)
        msgs = load_histories(db)["agent"]
        assert [m["content"] for m in msgs] == ["first", "second", "third"]

    def test_output_shape_matches_chat_state(self, tmp_path) -> None:
        """Each message dict has exactly 'role' and 'content' keys."""
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_message("agent", "user", "hello", db)
        msgs = load_histories(db)["agent"]
        assert set(msgs[0].keys()) == {"role", "content"}

    def test_multiple_agents_isolated(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_message("a", "user", "for a", db)
        save_message("b", "user", "for b", db)
        histories = load_histories(db)
        assert all(m["content"] == "for a" for m in histories["a"])
        assert all(m["content"] == "for b" for m in histories["b"])


def _sample_agent(**overrides: object) -> AgentDefinition:
    """Create a minimal AgentDefinition with optional field overrides."""
    defaults = {
        "name": "test-agent",
        "role": "Tester",
        "goal": "Test things.",
    }
    defaults.update(overrides)
    return AgentDefinition(**defaults)  # type: ignore[arg-type]


class TestSaveAgent:
    def test_insert_and_retrieve(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        agent = _sample_agent()
        agent_id = save_agent(agent, db)
        assert agent_id > 0
        loaded = load_agent_by_name("test-agent", db)
        assert loaded is not None
        assert loaded.name == "test-agent"
        assert loaded.role == "Tester"
        assert loaded.id == agent_id

    def test_upsert_on_conflict(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_sample_agent(role="v1"), db)
        save_agent(_sample_agent(role="v2"), db)
        loaded = load_agent_by_name("test-agent", db)
        assert loaded is not None
        assert loaded.role == "v2"

    def test_personality_fields_round_trip(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        agent = _sample_agent(
            traits="calm, analytical",
            dispositions="cautious, thorough",
            guidelines="always cite sources",
        )
        save_agent(agent, db)
        loaded = load_agent_by_name("test-agent", db)
        assert loaded is not None
        assert loaded.traits == "calm, analytical"
        assert loaded.dispositions == "cautious, thorough"
        assert loaded.guidelines == "always cite sources"

    def test_skills_and_tools_json_round_trip(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        agent = _sample_agent(skills=["research", "analysis"], tools=["web_search"])
        save_agent(agent, db)
        loaded = load_agent_by_name("test-agent", db)
        assert loaded is not None
        assert loaded.skills == ["research", "analysis"]
        assert loaded.tools == ["web_search"]


class TestLoadAllAgentsFromDb:
    def test_empty_db_returns_empty_dict(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        assert load_all_agents_from_db(db) == {}

    def test_returns_all_agents_keyed_by_name(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_sample_agent(name="alpha"), db)
        save_agent(_sample_agent(name="bravo"), db)
        agents = load_all_agents_from_db(db)
        assert len(agents) == 2
        assert "alpha" in agents
        assert "bravo" in agents


class TestDeleteAgent:
    def test_deletes_existing_agent(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_sample_agent(), db)
        assert delete_agent("test-agent", db) is True
        assert load_agent_by_name("test-agent", db) is None

    def test_returns_false_for_missing_agent(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        assert delete_agent("nonexistent", db) is False


class TestLoadAgentByName:
    def test_returns_none_for_missing(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        assert load_agent_by_name("ghost", db) is None


class TestSeedAgentsFromYaml:
    def test_seeds_empty_db(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        # Create a minimal YAML agents dir
        agents_dir = tmp_path / "agents"
        agents_dir.mkdir()
        (agents_dir / "bot.yaml").write_text(
            "name: bot\nrole: Bot\ngoal: Be a bot.\nskills: []\n"
        )
        count = seed_agents_from_yaml(db, agents_dir)
        assert count == 1
        assert load_agent_by_name("bot", db) is not None

    def test_skips_when_agents_exist(self, tmp_path) -> None:
        db: str = str(tmp_path / "test.db")
        init_db(db)
        save_agent(_sample_agent(), db)
        agents_dir = tmp_path / "agents"
        agents_dir.mkdir()
        (agents_dir / "bot.yaml").write_text(
            "name: bot\nrole: Bot\ngoal: Be a bot.\nskills: []\n"
        )
        count = seed_agents_from_yaml(db, agents_dir)
        assert count == 0
        assert load_agent_by_name("bot", db) is None

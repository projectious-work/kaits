"""Tests for the SQLite persistence layer."""

from kaits.db import init_db, load_histories, save_message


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

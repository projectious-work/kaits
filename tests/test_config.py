"""Tests for the configuration module."""

from __future__ import annotations

from kaits.config import Settings


class TestSettings:
    def test_defaults(self):
        s = Settings()
        assert s.app_name == "kaits"
        assert s.db_path == "kaits.db"
        assert s.log_level == "INFO"
        assert s.log_dir == "logs"
        assert s.log_file_enabled == ""
        assert s.log_max_bytes == 1_048_576
        assert s.log_backup_count == 3
        assert s.default_model_provider == "anthropic"
        assert s.default_model_name == "claude-haiku-4-5-20251001"
        assert s.anthropic_api_key == ""
        assert s.openai_api_key == ""

    def test_from_env_picks_up_env_vars(self, monkeypatch):
        monkeypatch.setenv("DB_PATH", "/tmp/test.db")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
        s = Settings.from_env()
        assert s.db_path == "/tmp/test.db"
        assert s.log_level == "DEBUG"
        assert s.anthropic_api_key == "sk-ant-test"

    def test_from_env_uses_defaults_when_env_not_set(self, monkeypatch):
        monkeypatch.delenv("DB_PATH", raising=False)
        monkeypatch.delenv("LOG_LEVEL", raising=False)
        s = Settings.from_env()
        assert s.db_path == "kaits.db"
        assert s.log_level == "INFO"

    def test_from_env_env_vars_are_case_insensitive_field_names(self, monkeypatch):
        """Field 'app_name' maps to env var 'APP_NAME'."""
        monkeypatch.setenv("APP_NAME", "test-app")
        s = Settings.from_env()
        assert s.app_name == "test-app"


class TestSetupLogging:
    def test_console_only_by_default(self, monkeypatch):
        """Without LOG_FILE_ENABLED, only the console handler is configured."""
        import logging

        monkeypatch.setattr("kaits.config.settings.log_file_enabled", "")

        from kaits.config import setup_logging

        setup_logging()
        root = logging.getLogger()
        handler_types = {type(h).__name__ for h in root.handlers}
        assert "StreamHandler" in handler_types
        assert "RotatingFileHandler" not in handler_types

    def test_file_handler_when_enabled(self, tmp_path, monkeypatch):
        """With LOG_FILE_ENABLED=1, both console and file handlers are configured."""
        import logging

        monkeypatch.setattr("kaits.config.settings.log_file_enabled", "1")
        monkeypatch.setattr("kaits.config.settings.log_dir", str(tmp_path / "logs"))
        monkeypatch.setattr("kaits.config.settings.app_name", "test")

        from kaits.config import setup_logging

        setup_logging()
        root = logging.getLogger()
        handler_types = {type(h).__name__ for h in root.handlers}
        assert "StreamHandler" in handler_types
        assert "RotatingFileHandler" in handler_types
        assert (tmp_path / "logs").is_dir()

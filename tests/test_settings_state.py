"""Tests for SettingsState — settings page state management (BACK-066)."""

from __future__ import annotations

from pathlib import Path

from kaits.budget import BudgetCap, init_budget_tables, save_budget_cap
from kaits.company import CompanyProfile, set_company_profile
from kaits.config import settings
from kaits.db import init_db, save_agent, save_task
from kaits.agents import AgentDefinition
from kaits.state.settings import SettingsState
from kaits.tasks import TaskDefinition


def _make_state(db_path: str = ":memory:", company_path: str = "") -> SettingsState:
    state = SettingsState()  # type: ignore[call-arg]
    state._db_path = db_path
    if company_path:
        state._company_yaml_path = company_path
    return state


async def _drain(gen: object) -> None:
    if hasattr(gen, "__anext__"):
        async for _ in gen:
            pass
    else:
        await gen


class TestOnLoad:
    async def test_loads_system_counts(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        save_agent(AgentDefinition(name="a1", role="R", goal="G"), db)
        save_agent(AgentDefinition(name="a2", role="R", goal="G"), db)
        save_task(TaskDefinition(title="T", goal="G"), db)
        state = _make_state(db)
        await _drain(state.on_load())
        info = state.system_info
        assert info["agents"] == "2"
        assert info["tasks"] == "1"

    async def test_loads_empty_db(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.system_info["agents"] == "0"

    async def test_loads_company_profile(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        company_yaml = tmp_path / "company.yaml"
        company_yaml.write_text("name: TestCo\nmission: Testing\ndepartments:\n  - dev\n")
        state = _make_state(db, str(company_yaml))
        await _drain(state.on_load())
        assert state.company_name == "TestCo"
        assert state.company_mission == "Testing"
        assert "dev" in state.company_departments

    async def test_loads_budget_caps(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        init_budget_tables(db)
        save_budget_cap(BudgetCap(scope_type="global", period="monthly", limit_usd=10.0), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.budget_caps_list) == 1

    async def test_loads_settings_defaults(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.model_provider == settings.default_model_provider
        assert state.log_level == settings.log_level


class TestSaveCompany:
    async def test_saves_to_yaml(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        company_yaml = tmp_path / "company.yaml"
        state = _make_state(db, str(company_yaml))
        state.company_name = "NewCo"
        state.company_mission = "Build great things"
        state.company_departments = "eng, qa"
        await _drain(state.save_company())
        assert company_yaml.exists()
        content = company_yaml.read_text()
        assert "NewCo" in content
        assert state.company_saved is True

    async def test_validates_name_required(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db, str(tmp_path / "company.yaml"))
        state.company_name = ""
        await _drain(state.save_company())
        assert len(state.company_errors) > 0
        assert state.company_saved is False


class TestSaveModel:
    def test_saves_to_settings(self):
        state = _make_state()
        state.model_provider = "openai"
        state.model_name = "gpt-4o"
        state.token_prices_json = ""
        state.save_model()
        assert settings.default_model_provider == "openai"
        assert settings.default_model_name == "gpt-4o"
        assert state.model_saved is True
        # Reset
        settings.default_model_provider = "anthropic"
        settings.default_model_name = "claude-haiku-4-5-20251001"

    def test_invalid_json_error(self):
        state = _make_state()
        state.token_prices_json = "{invalid json"
        state.save_model()
        assert len(state.model_errors) > 0
        assert state.model_saved is False


class TestBudgetCaps:
    async def test_add_cap(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_cap_scope_type = "global"
        state.new_cap_period = "monthly"
        state.new_cap_limit_usd = "5.00"
        state.budget_alert_pct = "80"
        await _drain(state.add_budget_cap())
        assert len(state.budget_caps_list) == 1
        assert state.budget_saved is True

    async def test_invalid_limit(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        state.new_cap_limit_usd = "abc"
        await _drain(state.add_budget_cap())
        assert len(state.budget_errors) > 0

    async def test_delete_cap(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        init_budget_tables(db)
        cap_id = save_budget_cap(BudgetCap(scope_type="global", period="daily", limit_usd=1.0), db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert len(state.budget_caps_list) == 1
        await _drain(state.remove_budget_cap(str(cap_id)))
        assert len(state.budget_caps_list) == 0


class TestSaveLogging:
    def test_saves_to_settings(self):
        state = _make_state()
        state.log_level = "DEBUG"
        state.log_file_enabled = True
        state.log_dir = "custom_logs"
        state.save_logging()
        assert settings.log_level == "DEBUG"
        assert settings.log_file_enabled == "1"
        assert settings.log_dir == "custom_logs"
        assert state.logging_saved is True
        # Reset
        settings.log_level = "INFO"
        settings.log_file_enabled = ""
        settings.log_dir = "logs"


class TestSystemInfo:
    async def test_version_present(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.system_info["version"] != ""

    async def test_db_path_present(self, tmp_path):
        db = str(tmp_path / "test.db")
        init_db(db)
        state = _make_state(db)
        await _drain(state.on_load())
        assert state.system_info["db_path"] == db

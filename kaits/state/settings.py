"""Settings state — configuration page for company, model, budget, logging, API keys (BACK-066)."""

import asyncio
import json
import logging
from pathlib import Path

import reflex as rx

from kaits.budget import (
    BudgetCap,
    delete_budget_cap,
    load_budget_caps,
    save_budget_cap,
)
from kaits.company import (
    DEFAULT_CONFIG_PATH,
    CompanyProfile,
    company_to_yaml,
    load_company_profile,
    set_company_profile,
    validate_company_data,
)
from kaits.config import settings
from kaits.db import get_system_counts, init_db

logger = logging.getLogger(__name__)


class SettingsState(rx.State):
    """State for the settings/configuration page."""

    # --- Company Profile ---
    company_name: str = ""
    company_mission: str = ""
    company_departments: str = ""  # comma-separated
    company_description: str = ""
    company_errors: list[str] = []
    company_saved: bool = False

    # --- Model Configuration ---
    model_provider: str = ""
    model_name: str = ""
    token_prices_json: str = ""
    model_errors: list[str] = []
    model_saved: bool = False

    # --- Budget ---
    budget_alert_pct: str = "80"
    _budget_caps: list[BudgetCap] = []
    new_cap_scope_type: str = "global"
    new_cap_scope_id: str = ""
    new_cap_period: str = "monthly"
    new_cap_limit_usd: str = ""
    budget_errors: list[str] = []
    budget_saved: bool = False

    # --- Logging ---
    log_level: str = "INFO"
    log_file_enabled: bool = False
    log_dir: str = "logs"
    logging_saved: bool = False

    # --- API Keys ---
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    _validation_results: dict[str, str] = {}
    validating: bool = False

    # --- System Info ---
    _agent_count: int = 0
    _task_count: int = 0
    _event_count: int = 0
    _project_count: int = 0

    # --- Internal ---
    _db_path: str = settings.db_path
    _company_yaml_path: str = str(DEFAULT_CONFIG_PATH)

    # --- Lifecycle ---

    async def on_load(self) -> None:
        """Load all settings from config, company profile, budget caps, and DB counts."""
        await asyncio.to_thread(init_db, self._db_path)

        # Company profile
        profile = load_company_profile(Path(self._company_yaml_path))
        self.company_name = profile.name
        self.company_mission = profile.mission
        self.company_departments = ", ".join(profile.departments)
        self.company_description = profile.description

        # Model config
        self.model_provider = settings.default_model_provider
        self.model_name = settings.default_model_name
        self.token_prices_json = settings.token_prices_json

        # Budget
        self.budget_alert_pct = str(settings.budget_alert_pct)
        self._budget_caps = await asyncio.to_thread(load_budget_caps, self._db_path)

        # Logging
        self.log_level = settings.log_level
        self.log_file_enabled = settings.log_file_enabled in ("1", "true", "True")
        self.log_dir = settings.log_dir

        # API keys (show current from settings, masked in UI)
        self.anthropic_api_key = settings.anthropic_api_key
        self.openai_api_key = settings.openai_api_key

        # System info
        counts = await asyncio.to_thread(get_system_counts, self._db_path)
        self._agent_count = counts.get("agents", 0)
        self._task_count = counts.get("tasks", 0)
        self._event_count = counts.get("event_log", 0)
        self._project_count = counts.get("projects", 0)

    # --- Explicit setters ---

    def set_company_name(self, v: str) -> None:
        self.company_name = v

    def set_company_mission(self, v: str) -> None:
        self.company_mission = v

    def set_company_departments(self, v: str) -> None:
        self.company_departments = v

    def set_company_description(self, v: str) -> None:
        self.company_description = v

    def set_model_provider(self, v: str) -> None:
        self.model_provider = v

    def set_model_name(self, v: str) -> None:
        self.model_name = v

    def set_token_prices_json(self, v: str) -> None:
        self.token_prices_json = v

    def set_budget_alert_pct(self, v: str) -> None:
        self.budget_alert_pct = v

    def set_new_cap_scope_type(self, v: str) -> None:
        self.new_cap_scope_type = v

    def set_new_cap_scope_id(self, v: str) -> None:
        self.new_cap_scope_id = v

    def set_new_cap_period(self, v: str) -> None:
        self.new_cap_period = v

    def set_new_cap_limit_usd(self, v: str) -> None:
        self.new_cap_limit_usd = v

    def set_log_level(self, v: str) -> None:
        self.log_level = v

    def set_log_file_enabled(self, v: bool) -> None:
        self.log_file_enabled = v

    def set_log_dir(self, v: str) -> None:
        self.log_dir = v

    def set_anthropic_api_key(self, v: str) -> None:
        self.anthropic_api_key = v

    def set_openai_api_key(self, v: str) -> None:
        self.openai_api_key = v

    # --- Computed vars ---

    @rx.var
    def budget_caps_list(self) -> list[dict[str, str]]:
        return [
            {
                "id": str(c.id or 0),
                "scope_type": c.scope_type,
                "scope_id": c.scope_id or "(all)",
                "period": c.period,
                "limit_usd": f"${c.limit_usd:.2f}",
                "alert_pct": str(c.alert_pct),
            }
            for c in self._budget_caps
        ]

    @rx.var
    def system_info(self) -> dict[str, str]:
        return {
            "version": "0.5.0",
            "db_path": self._db_path,
            "agents": str(self._agent_count),
            "tasks": str(self._task_count),
            "events": str(self._event_count),
            "projects": str(self._project_count),
        }

    @rx.var
    def anthropic_validation_status(self) -> str:
        return self._validation_results.get("anthropic", "")

    @rx.var
    def openai_validation_status(self) -> str:
        return self._validation_results.get("openai", "")

    # --- Save handlers ---

    async def save_company(self) -> None:
        """Validate and save company profile to YAML."""
        self.company_errors = []
        self.company_saved = False

        data = {"name": self.company_name.strip()}
        errors = validate_company_data(data)
        if errors:
            self.company_errors = errors
            return

        departments = [d.strip() for d in self.company_departments.split(",") if d.strip()]
        profile = CompanyProfile(
            name=self.company_name.strip(),
            mission=self.company_mission.strip(),
            departments=departments,
            description=self.company_description.strip(),
        )

        yaml_str = company_to_yaml(profile)
        try:
            Path(self._company_yaml_path).write_text(yaml_str)
        except OSError:
            logger.exception("Failed to write company.yaml")
            self.company_errors.append("Failed to write company.yaml")
            return

        set_company_profile(profile)
        self.company_saved = True

    def save_model(self) -> None:
        """Save model configuration to in-memory settings."""
        self.model_errors = []
        self.model_saved = False

        if self.token_prices_json.strip():
            try:
                json.loads(self.token_prices_json)
            except json.JSONDecodeError as e:
                self.model_errors.append(f"Invalid JSON: {e}")
                return

        settings.default_model_provider = self.model_provider
        settings.default_model_name = self.model_name
        settings.token_prices_json = self.token_prices_json.strip()
        self.model_saved = True

    def save_logging(self) -> None:
        """Save logging configuration to in-memory settings."""
        settings.log_level = self.log_level
        settings.log_file_enabled = "1" if self.log_file_enabled else ""
        settings.log_dir = self.log_dir
        self.logging_saved = True

    async def add_budget_cap(self) -> None:
        """Add a new budget cap from form fields."""
        self.budget_errors = []

        try:
            limit = float(self.new_cap_limit_usd)
            if limit <= 0:
                raise ValueError("must be positive")
        except (ValueError, TypeError):
            self.budget_errors.append("Limit must be a positive number.")
            return

        cap = BudgetCap(
            scope_type=self.new_cap_scope_type,
            scope_id=self.new_cap_scope_id.strip(),
            period=self.new_cap_period,
            limit_usd=limit,
            alert_pct=int(self.budget_alert_pct) if self.budget_alert_pct.isdigit() else 80,
        )
        await asyncio.to_thread(save_budget_cap, cap, self._db_path)
        self._budget_caps = await asyncio.to_thread(load_budget_caps, self._db_path)
        self.new_cap_limit_usd = ""
        self.new_cap_scope_id = ""
        self.budget_saved = True

    async def remove_budget_cap(self, cap_id: str) -> None:
        """Delete a budget cap by ID."""
        await asyncio.to_thread(delete_budget_cap, int(cap_id), self._db_path)
        self._budget_caps = await asyncio.to_thread(load_budget_caps, self._db_path)

    async def validate_api_keys(self) -> None:
        """Validate API keys by calling provider endpoints."""
        self.validating = True
        self._validation_results = {}

        results: dict[str, str] = {}

        if self.anthropic_api_key:
            try:
                import anthropic as anthropic_sdk

                client = anthropic_sdk.Anthropic(api_key=self.anthropic_api_key)
                await asyncio.to_thread(client.models.list)
                results["anthropic"] = "valid"
            except ImportError:
                results["anthropic"] = "SDK not installed"
            except Exception as e:
                results["anthropic"] = str(e)[:120]
        else:
            results["anthropic"] = "not configured"

        if self.openai_api_key:
            try:
                import openai as openai_sdk

                client = openai_sdk.OpenAI(api_key=self.openai_api_key)
                await asyncio.to_thread(client.models.list)
                results["openai"] = "valid"
            except ImportError:
                results["openai"] = "SDK not installed"
            except Exception as e:
                results["openai"] = str(e)[:120]
        else:
            results["openai"] = "not configured"

        self._validation_results = results
        self.validating = False

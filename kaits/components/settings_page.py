"""Settings page — configuration cards for company, model, budget, logging, keys (BACK-066)."""

import reflex as rx

from kaits.state.settings import SettingsState


def _section_header(title: str, description: str) -> rx.Component:
    """Card section header with title and description."""
    return rx.flex(
        rx.heading(title, size="3"),
        rx.text(description, size="1", color="var(--gray-10)"),
        direction="column",
        spacing="1",
    )


def _save_row(
    label: str, handler: rx.EventHandler, saved_var: rx.Var, errors_var: rx.Var | None = None
) -> rx.Component:
    """Save button with success feedback and optional error display."""
    children = []
    if errors_var is not None:
        children.append(
            rx.cond(
                errors_var.length() > 0,
                rx.callout(
                    rx.foreach(errors_var, lambda e: rx.text(e, size="2")),
                    icon="triangle_alert",
                    color_scheme="red",
                    width="100%",
                ),
            ),
        )
    children.append(
        rx.flex(
            rx.button(label, on_click=handler, size="2"),
            rx.cond(saved_var, rx.badge("Saved", color_scheme="green", size="2")),
            spacing="2",
            align="center",
        ),
    )
    return rx.flex(*children, direction="column", spacing="2", width="100%")


# ---------------------------------------------------------------------------
# Section cards
# ---------------------------------------------------------------------------


def _company_card() -> rx.Component:
    """Company profile settings card."""
    return rx.card(
        rx.flex(
            _section_header("Company Profile", "Organization identity injected into agent system prompts"),
            rx.flex(
                rx.text("Company Name", size="2", weight="medium"),
                rx.input(
                    value=SettingsState.company_name,
                    on_change=SettingsState.set_company_name,
                    size="3",
                    placeholder="e.g. Acme Corp",
                ),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("Mission", size="2", weight="medium"),
                rx.text_area(
                    value=SettingsState.company_mission,
                    on_change=SettingsState.set_company_mission,
                    size="3",
                    rows="2",
                    placeholder="What does this company do?",
                ),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("Departments", size="2", weight="medium"),
                rx.text("Comma-separated", size="1", color="var(--gray-9)"),
                rx.input(
                    value=SettingsState.company_departments,
                    on_change=SettingsState.set_company_departments,
                    size="3",
                    placeholder="engineering, product, qa, research",
                ),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("Description", size="2", weight="medium"),
                rx.text_area(
                    value=SettingsState.company_description,
                    on_change=SettingsState.set_company_description,
                    size="3",
                    rows="2",
                    placeholder="Additional context about the company",
                ),
                direction="column",
                spacing="1",
            ),
            _save_row(
                "Save Company Profile",
                SettingsState.save_company,
                SettingsState.company_saved,
                SettingsState.company_errors,
            ),
            direction="column",
            spacing="3",
            width="100%",
        ),
    )


def _model_card() -> rx.Component:
    """Model configuration settings card."""
    return rx.card(
        rx.flex(
            _section_header("Model Configuration", "Default model for new agents and token pricing"),
            rx.flex(
                rx.text("Default Provider", size="2", weight="medium"),
                rx.select(
                    ["anthropic", "openai"],
                    value=SettingsState.model_provider,
                    on_change=SettingsState.set_model_provider,
                    size="3",
                ),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("Default Model", size="2", weight="medium"),
                rx.input(
                    value=SettingsState.model_name,
                    on_change=SettingsState.set_model_name,
                    size="3",
                    placeholder="claude-haiku-4-5-20251001",
                ),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("Token Price Overrides (JSON)", size="2", weight="medium"),
                rx.text(
                    "Override default per-model pricing. Leave empty for defaults.", size="1", color="var(--gray-9)"
                ),
                rx.text_area(
                    value=SettingsState.token_prices_json,
                    on_change=SettingsState.set_token_prices_json,
                    size="3",
                    rows="3",
                    placeholder='{"model-name": {"input": 1.0, "output": 4.0}}',
                ),
                direction="column",
                spacing="1",
            ),
            _save_row(
                "Save Model Config", SettingsState.save_model, SettingsState.model_saved, SettingsState.model_errors
            ),
            direction="column",
            spacing="3",
            width="100%",
        ),
    )


def _cap_row(cap: dict) -> rx.Component:
    """Single budget cap row in the table."""
    return rx.flex(
        rx.text(cap["scope_type"], size="1", weight="medium", style={"minWidth": "70px"}),
        rx.text(cap["scope_id"], size="1", color="var(--gray-10)", style={"minWidth": "80px"}),
        rx.text(cap["period"], size="1", style={"minWidth": "60px"}),
        rx.text(
            cap["limit_usd"],
            size="1",
            weight="bold",
            color="var(--violet-11)",
            style={"fontFamily": "monospace", "minWidth": "70px"},
        ),
        rx.spacer(),
        rx.icon_button(
            rx.icon("trash-2", size=12),
            variant="ghost",
            color_scheme="red",
            size="1",
            on_click=SettingsState.remove_budget_cap(cap["id"]),
        ),
        spacing="2",
        align="center",
        padding="4px 0",
        border_bottom="1px solid var(--gray-4)",
    )


def _budget_card() -> rx.Component:
    """Budget and alerts settings card."""
    return rx.card(
        rx.flex(
            _section_header("Budget & Alerts", "Token cost budget caps and alert thresholds"),
            rx.flex(
                rx.text("Alert Threshold (%)", size="2", weight="medium"),
                rx.input(
                    value=SettingsState.budget_alert_pct,
                    on_change=SettingsState.set_budget_alert_pct,
                    size="3",
                    type="number",
                    placeholder="80",
                ),
                direction="column",
                spacing="1",
            ),
            # Existing caps
            rx.flex(
                rx.text("Budget Caps", size="2", weight="medium"),
                rx.cond(
                    SettingsState.budget_caps_list.length() > 0,
                    rx.flex(
                        rx.foreach(SettingsState.budget_caps_list, _cap_row),
                        direction="column",
                    ),
                    rx.text("No budget caps configured", size="1", color="var(--gray-9)"),
                ),
                direction="column",
                spacing="1",
            ),
            # Add new cap
            rx.separator(),
            rx.text("Add Budget Cap", size="2", weight="medium"),
            rx.flex(
                rx.select(
                    ["global", "project", "department"],
                    value=SettingsState.new_cap_scope_type,
                    on_change=SettingsState.set_new_cap_scope_type,
                    size="2",
                ),
                rx.input(
                    value=SettingsState.new_cap_scope_id,
                    on_change=SettingsState.set_new_cap_scope_id,
                    size="2",
                    placeholder="scope name (optional)",
                ),
                rx.select(
                    ["daily", "weekly", "monthly", "total"],
                    value=SettingsState.new_cap_period,
                    on_change=SettingsState.set_new_cap_period,
                    size="2",
                ),
                rx.input(
                    value=SettingsState.new_cap_limit_usd,
                    on_change=SettingsState.set_new_cap_limit_usd,
                    size="2",
                    placeholder="limit $",
                    type="number",
                ),
                rx.button("Add", on_click=SettingsState.add_budget_cap, size="2"),
                spacing="2",
                align="center",
                wrap="wrap",
            ),
            _save_row(
                "Save Alert Threshold",
                SettingsState.save_logging,
                SettingsState.budget_saved,
                SettingsState.budget_errors,
            ),
            direction="column",
            spacing="3",
            width="100%",
        ),
    )


def _logging_card() -> rx.Component:
    """Logging and debug settings card."""
    return rx.card(
        rx.flex(
            _section_header("Logging & Debug", "Log level and file output configuration"),
            rx.callout("Changes take effect on next restart.", icon="info", color_scheme="blue", size="1"),
            rx.flex(
                rx.text("Log Level", size="2", weight="medium"),
                rx.select(
                    ["DEBUG", "INFO", "WARNING", "ERROR"],
                    value=SettingsState.log_level,
                    on_change=SettingsState.set_log_level,
                    size="3",
                ),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("File Logging", size="2", weight="medium"),
                rx.switch(checked=SettingsState.log_file_enabled, on_change=SettingsState.set_log_file_enabled),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("Log Directory", size="2", weight="medium"),
                rx.input(
                    value=SettingsState.log_dir, on_change=SettingsState.set_log_dir, size="3", placeholder="logs/"
                ),
                direction="column",
                spacing="1",
            ),
            _save_row("Save Logging", SettingsState.save_logging, SettingsState.logging_saved),
            direction="column",
            spacing="3",
            width="100%",
        ),
    )


def _api_keys_card() -> rx.Component:
    """API key configuration card."""
    return rx.card(
        rx.flex(
            _section_header("API Keys", "Provider API keys for LLM access"),
            rx.callout(
                "Keys are stored in environment variables. Changes are session-only.",
                icon="shield",
                color_scheme="blue",
                size="1",
            ),
            rx.flex(
                rx.text("Anthropic API Key", size="2", weight="medium"),
                rx.input(
                    value=SettingsState.anthropic_api_key,
                    on_change=SettingsState.set_anthropic_api_key,
                    size="3",
                    type="password",
                    placeholder="sk-ant-...",
                ),
                rx.cond(
                    SettingsState.anthropic_validation_status != "",
                    rx.badge(
                        SettingsState.anthropic_validation_status,
                        color_scheme=rx.cond(SettingsState.anthropic_validation_status == "valid", "green", "red"),
                        size="1",
                    ),
                ),
                direction="column",
                spacing="1",
            ),
            rx.flex(
                rx.text("OpenAI API Key", size="2", weight="medium"),
                rx.input(
                    value=SettingsState.openai_api_key,
                    on_change=SettingsState.set_openai_api_key,
                    size="3",
                    type="password",
                    placeholder="sk-...",
                ),
                rx.cond(
                    SettingsState.openai_validation_status != "",
                    rx.badge(
                        SettingsState.openai_validation_status,
                        color_scheme=rx.cond(SettingsState.openai_validation_status == "valid", "green", "red"),
                        size="1",
                    ),
                ),
                direction="column",
                spacing="1",
            ),
            rx.button(
                rx.cond(SettingsState.validating, "Validating...", "Validate Keys"),
                on_click=SettingsState.validate_api_keys,
                size="2",
                loading=SettingsState.validating,
            ),
            direction="column",
            spacing="3",
            width="100%",
        ),
    )


def _system_info_card() -> rx.Component:
    """Read-only system information card."""
    info = SettingsState.system_info
    return rx.card(
        rx.flex(
            rx.flex(
                _section_header("System Info", "Read-only system statistics"),
                rx.badge("read-only", variant="surface", color_scheme="gray", size="1"),
                justify="between",
                align="start",
                width="100%",
            ),
            rx.flex(
                rx.flex(
                    rx.text("Version", size="1", color="var(--gray-10)"),
                    rx.text(info["version"], size="2", weight="bold"),
                    direction="column",
                    spacing="0",
                ),
                rx.flex(
                    rx.text("Database", size="1", color="var(--gray-10)"),
                    rx.text(info["db_path"], size="2", style={"fontFamily": "monospace"}),
                    direction="column",
                    spacing="0",
                ),
                rx.flex(
                    rx.text("Agents", size="1", color="var(--gray-10)"),
                    rx.text(info["agents"], size="2", weight="bold"),
                    direction="column",
                    spacing="0",
                ),
                rx.flex(
                    rx.text("Tasks", size="1", color="var(--gray-10)"),
                    rx.text(info["tasks"], size="2", weight="bold"),
                    direction="column",
                    spacing="0",
                ),
                rx.flex(
                    rx.text("Events", size="1", color="var(--gray-10)"),
                    rx.text(info["events"], size="2", weight="bold"),
                    direction="column",
                    spacing="0",
                ),
                rx.flex(
                    rx.text("Projects", size="1", color="var(--gray-10)"),
                    rx.text(info["projects"], size="2", weight="bold"),
                    direction="column",
                    spacing="0",
                ),
                columns="3",
                spacing="3",
                width="100%",
            ),
            direction="column",
            spacing="3",
            width="100%",
        ),
    )


# ---------------------------------------------------------------------------
# Page content
# ---------------------------------------------------------------------------


def settings_page_content() -> rx.Component:
    """Full settings page — scrollable two-column grid of cards."""
    return rx.flex(
        rx.heading("Settings", size="5", padding="16px"),
        rx.flex(
            # Column A
            rx.flex(
                _company_card(),
                _budget_card(),
                _api_keys_card(),
                direction="column",
                spacing="3",
                flex="1",
            ),
            # Column B
            rx.flex(
                _model_card(),
                _logging_card(),
                _system_info_card(),
                direction="column",
                spacing="3",
                flex="1",
            ),
            spacing="3",
            padding="0 16px 16px",
            width="100%",
        ),
        direction="column",
        height="100vh",
        overflow_y="auto",
    )

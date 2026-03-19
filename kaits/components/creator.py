"""Character creator component — guided multi-step agent creation wizard."""

import reflex as rx

from kaits.state.creator import CreatorState


def _step_identity() -> rx.Component:
    """Step 1: Name, role, and goal."""
    return rx.flex(
        rx.heading("Identity", size="4"),
        rx.text("Who is this agent?", size="2", color_scheme="gray"),
        rx.flex(
            rx.text("Name", size="2", weight="medium"),
            rx.input(
                value=CreatorState.agent_name,
                placeholder="e.g. analyst",
                on_change=CreatorState.set_agent_name,
                size="3",
                disabled=CreatorState.is_name_readonly,
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Role", size="2", weight="medium"),
            rx.input(
                value=CreatorState.agent_role,
                placeholder="e.g. Data Analyst",
                on_change=CreatorState.set_agent_role,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Goal", size="2", weight="medium"),
            rx.text_area(
                value=CreatorState.agent_goal,
                placeholder="What does this agent do? What is its purpose?",
                on_change=CreatorState.set_agent_goal,
                size="3",
                rows="3",
            ),
            direction="column",
            spacing="1",
        ),
        direction="column",
        spacing="3",
        width="100%",
    )


def _step_personality() -> rx.Component:
    """Step 2: Free-text personality fields (DEC-019)."""
    return rx.flex(
        rx.heading("Personality", size="4"),
        rx.text(
            "Define your agent's character. These free-text fields are interpreted "
            "by the LLM at runtime — be as creative as you like.",
            size="2",
            color_scheme="gray",
        ),
        rx.flex(
            rx.text("Traits", size="2", weight="medium"),
            rx.text("Tone, communication style, persona voice", size="1", color_scheme="gray"),
            rx.text_area(
                value=CreatorState.agent_traits,
                placeholder="e.g. calm, analytical, slightly formal, uses metaphors from nature",
                on_change=CreatorState.set_agent_traits,
                size="3",
                rows="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Dispositions", size="2", weight="medium"),
            rx.text("Tendencies and biases in decision-making", size="1", color_scheme="gray"),
            rx.text_area(
                value=CreatorState.agent_dispositions,
                placeholder="e.g. cautious about external dependencies, favours simplicity over cleverness",
                on_change=CreatorState.set_agent_dispositions,
                size="3",
                rows="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Guidelines", size="2", weight="medium"),
            rx.text("Behavioural rules and constraints", size="1", color_scheme="gray"),
            rx.text_area(
                value=CreatorState.agent_guidelines,
                placeholder="e.g. always cite sources, never make up data, ask clarifying questions before acting",
                on_change=CreatorState.set_agent_guidelines,
                size="3",
                rows="3",
            ),
            direction="column",
            spacing="1",
        ),
        direction="column",
        spacing="3",
        width="100%",
    )


def _step_configuration() -> rx.Component:
    """Step 3: Model, tools, autonomy — with gate enforcement info."""
    return rx.flex(
        rx.heading("Configuration", size="4"),
        rx.text(
            "Technical settings for this agent. New agents start at junior level.",
            size="2",
            color_scheme="gray",
        ),
        # Gate info callout
        rx.callout(
            rx.text(
                "Junior agents are limited to: supervised autonomy, "
                "Haiku-class models, max 3 tools. Earn XP to unlock more.",
                size="2",
            ),
            icon="info",
            color_scheme="blue",
            width="100%",
        ),
        rx.flex(
            rx.text("Model Provider", size="2", weight="medium"),
            rx.select(
                ["anthropic", "openai"],
                value=CreatorState.agent_model_provider,
                on_change=CreatorState.set_agent_model_provider,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Model Name", size="2", weight="medium"),
            rx.input(
                value=CreatorState.agent_model_name,
                placeholder="claude-haiku-4-5-20251001",
                on_change=CreatorState.set_agent_model_name,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Base URL (optional)", size="2", weight="medium"),
            rx.text("For OpenAI-compatible providers (Ollama, vLLM, etc.)", size="1", color_scheme="gray"),
            rx.input(
                value=CreatorState.agent_model_base_url,
                placeholder="http://localhost:11434/v1",
                on_change=CreatorState.set_agent_model_base_url,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Autonomy", size="2", weight="medium"),
            rx.select(
                ["supervised", "guided", "autonomous"],
                value=CreatorState.agent_autonomy,
                on_change=CreatorState.set_agent_autonomy,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Department", size="2", weight="medium"),
            rx.text("Used for task routing and floor plan placement", size="1", color_scheme="gray"),
            rx.input(
                value=CreatorState.agent_department,
                placeholder="e.g. engineering, qa, product",
                on_change=CreatorState.set_agent_department,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Reports To", size="2", weight="medium"),
            rx.text("Agent name of direct manager (for escalation)", size="1", color_scheme="gray"),
            rx.input(
                value=CreatorState.agent_reports_to,
                placeholder="e.g. cto, lead-engineer (optional)",
                on_change=CreatorState.set_agent_reports_to,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Skills (comma-separated)", size="2", weight="medium"),
            rx.input(
                value=CreatorState.agent_skills,
                placeholder="research, analysis, coding",
                on_change=CreatorState.set_agent_skills,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("Tools (comma-separated)", size="2", weight="medium"),
            rx.input(
                value=CreatorState.agent_tools,
                placeholder="web_search, file_read",
                on_change=CreatorState.set_agent_tools,
                size="3",
            ),
            direction="column",
            spacing="1",
        ),
        rx.flex(
            rx.text("System Prompt", size="2", weight="medium"),
            rx.text_area(
                value=CreatorState.agent_system_prompt,
                placeholder="Instructions the agent receives at the start of every conversation...",
                on_change=CreatorState.set_agent_system_prompt,
                size="3",
                rows="4",
            ),
            direction="column",
            spacing="1",
        ),
        direction="column",
        spacing="3",
        width="100%",
    )


def _review_row(label: str, value: rx.Var[str]) -> rx.Component:
    """A single label: value row in the review summary."""
    return rx.flex(
        rx.text(label, size="2", weight="medium", min_width="100px"),
        rx.text(value, size="2"),
        spacing="2",
        width="100%",
    )


def _step_review() -> rx.Component:
    """Step 4: Review all fields before creating."""
    summary = CreatorState.review_summary
    return rx.flex(
        rx.heading("Review", size="4"),
        rx.text("Check everything looks right, then create your agent.", size="2", color_scheme="gray"),
        rx.separator(),
        rx.heading("Identity", size="3"),
        _review_row("Name", summary["name"]),
        _review_row("Role", summary["role"]),
        _review_row("Goal", summary["goal"]),
        rx.separator(),
        rx.heading("Personality", size="3"),
        _review_row("Traits", summary["traits"]),
        _review_row("Dispositions", summary["dispositions"]),
        _review_row("Guidelines", summary["guidelines"]),
        rx.separator(),
        rx.heading("Configuration", size="3"),
        _review_row("Model", summary["model"]),
        _review_row("Autonomy", summary["autonomy"]),
        _review_row("Skills", summary["skills"]),
        _review_row("Tools", summary["tools"]),
        _review_row("System Prompt", summary["system_prompt"]),
        _review_row("Department", summary["department"]),
        _review_row("Reports To", summary["reports_to"]),
        # Gate violations warning
        rx.cond(
            CreatorState.gate_warnings.length() > 0,
            rx.callout(
                rx.flex(
                    rx.text("Gate violations (will be enforced at runtime):", size="2", weight="bold"),
                    rx.foreach(CreatorState.gate_warnings, lambda w: rx.text(w, size="2")),
                    direction="column",
                    spacing="1",
                ),
                icon="triangle_alert",
                color_scheme="orange",
                width="100%",
            ),
        ),
        direction="column",
        spacing="2",
        width="100%",
    )


def _step_content() -> rx.Component:
    """Render the current step's content."""
    return rx.match(
        CreatorState.current_step,
        ("identity", _step_identity()),
        ("personality", _step_personality()),
        ("configuration", _step_configuration()),
        ("review", _step_review()),
        _step_identity(),  # fallback
    )


def _error_list() -> rx.Component:
    """Display validation errors if any."""
    return rx.cond(
        CreatorState.errors.length() > 0,
        rx.callout(
            rx.flex(
                rx.foreach(CreatorState.errors, lambda e: rx.text(e, size="2")),
                direction="column",
                spacing="1",
            ),
            icon="triangle_alert",
            color_scheme="red",
            width="100%",
        ),
    )


def _nav_buttons() -> rx.Component:
    """Back / Next / Create navigation buttons."""
    return rx.flex(
        rx.cond(
            CreatorState.can_go_back,
            rx.button("Back", variant="soft", on_click=CreatorState.prev_step, size="3"),
            rx.box(),  # spacer
        ),
        rx.spacer(),
        rx.cond(
            CreatorState.is_final_step,
            rx.button(
                CreatorState.save_button_label,
                color_scheme="green",
                on_click=CreatorState.create_agent,
                size="3",
            ),
            rx.button("Next", on_click=CreatorState.next_step, size="3"),
        ),
        width="100%",
        align="center",
    )


def character_creator_dialog() -> rx.Component:
    """The full character creator as a dialog overlay."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.flex(
                rx.flex(
                    rx.dialog.title(CreatorState.creator_title),
                    rx.badge(CreatorState.step_label, variant="outline"),
                    justify="between",
                    align="center",
                    width="100%",
                ),
                rx.separator(),
                rx.scroll_area(
                    _step_content(),
                    max_height="60vh",
                    width="100%",
                ),
                _error_list(),
                rx.separator(),
                _nav_buttons(),
                direction="column",
                spacing="3",
                padding="4px",
            ),
            max_width="600px",
        ),
        open=CreatorState.show_creator,
        on_open_change=lambda open: rx.cond(open, CreatorState.open_creator, CreatorState.close_creator),  # type: ignore[arg-type]
    )

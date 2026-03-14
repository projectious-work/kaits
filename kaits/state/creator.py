"""Character creator state — guided agent creation wizard."""

import asyncio
import logging
import sqlite3
from typing import Any

import reflex as rx

from kaits.agents import AgentDefinition, validate_agent_data
from kaits.config import settings
from kaits.db import load_all_agents_from_db, save_agent
from kaits.progression import check_gate_violations

logger = logging.getLogger(__name__)

# Wizard step names (ordered).
STEPS = ("identity", "personality", "configuration", "review")


class CreatorState(rx.State):
    """State for the multi-step agent character creator."""

    # Wizard control
    show_creator: bool = False
    step_index: int = 0

    # Step 1: Identity
    agent_name: str = ""
    agent_role: str = ""
    agent_goal: str = ""

    # Step 2: Personality (free-text, DEC-019)
    agent_traits: str = ""
    agent_dispositions: str = ""
    agent_guidelines: str = ""

    # Step 3: Configuration
    agent_model_provider: str = settings.default_model_provider
    agent_model_name: str = settings.default_model_name
    agent_model_base_url: str = ""
    agent_system_prompt: str = ""
    agent_autonomy: str = "supervised"
    agent_skills: str = ""  # comma-separated input
    agent_tools: str = ""  # comma-separated input

    # Feedback
    errors: list[str] = []
    created_agent_name: str = ""

    # Database path (injectable for tests)
    _db_path: str = settings.db_path

    @rx.var
    def current_step(self) -> str:
        """Name of the current wizard step."""
        if 0 <= self.step_index < len(STEPS):
            return STEPS[self.step_index]
        return STEPS[0]

    @rx.var
    def step_label(self) -> str:
        """Human-readable step label like 'Step 2 of 4'."""
        return f"Step {self.step_index + 1} of {len(STEPS)}"

    @rx.var
    def can_go_back(self) -> bool:
        return self.step_index > 0

    @rx.var
    def is_final_step(self) -> bool:
        return self.step_index == len(STEPS) - 1

    @rx.var
    def review_summary(self) -> dict[str, str]:
        """Summary dict for the review step."""
        return {
            "name": self.agent_name,
            "role": self.agent_role,
            "goal": self.agent_goal,
            "traits": self.agent_traits or "(none)",
            "dispositions": self.agent_dispositions or "(none)",
            "guidelines": self.agent_guidelines or "(none)",
            "model": f"{self.agent_model_provider} / {self.agent_model_name}",
            "autonomy": self.agent_autonomy,
            "skills": self.agent_skills or "(none)",
            "tools": self.agent_tools or "(none)",
            "system_prompt": self.agent_system_prompt or "(none)",
        }

    @rx.var
    def gate_warnings(self) -> list[str]:
        """Check the current config against junior-level gates."""
        agent = self._build_agent()
        return check_gate_violations(agent)

    # Explicit setters (required since Reflex 0.8.9, auto-setters deprecated).
    def set_agent_name(self, value: str) -> None:
        self.agent_name = value

    def set_agent_role(self, value: str) -> None:
        self.agent_role = value

    def set_agent_goal(self, value: str) -> None:
        self.agent_goal = value

    def set_agent_traits(self, value: str) -> None:
        self.agent_traits = value

    def set_agent_dispositions(self, value: str) -> None:
        self.agent_dispositions = value

    def set_agent_guidelines(self, value: str) -> None:
        self.agent_guidelines = value

    def set_agent_model_provider(self, value: str) -> None:
        self.agent_model_provider = value

    def set_agent_model_name(self, value: str) -> None:
        self.agent_model_name = value

    def set_agent_model_base_url(self, value: str) -> None:
        self.agent_model_base_url = value

    def set_agent_system_prompt(self, value: str) -> None:
        self.agent_system_prompt = value

    def set_agent_autonomy(self, value: str) -> None:
        self.agent_autonomy = value

    def set_agent_skills(self, value: str) -> None:
        self.agent_skills = value

    def set_agent_tools(self, value: str) -> None:
        self.agent_tools = value

    def open_creator(self) -> None:
        """Open the creator dialog and reset all fields."""
        self.show_creator = True
        self.step_index = 0
        self.agent_name = ""
        self.agent_role = ""
        self.agent_goal = ""
        self.agent_traits = ""
        self.agent_dispositions = ""
        self.agent_guidelines = ""
        self.agent_model_provider = settings.default_model_provider
        self.agent_model_name = settings.default_model_name
        self.agent_model_base_url = ""
        self.agent_system_prompt = ""
        self.agent_autonomy = "supervised"
        self.agent_skills = ""
        self.agent_tools = ""
        self.errors = []
        self.created_agent_name = ""

    def close_creator(self) -> None:
        """Close the creator dialog."""
        self.show_creator = False

    def next_step(self) -> None:
        """Advance to the next wizard step after validation."""
        self.errors = []
        if self.step_index == 0:
            # Validate identity
            if not self.agent_name.strip():
                self.errors.append("Name is required.")
            if not self.agent_role.strip():
                self.errors.append("Role is required.")
            if not self.agent_goal.strip():
                self.errors.append("Goal is required.")
            if self.errors:
                return
        if self.step_index < len(STEPS) - 1:
            self.step_index += 1

    def prev_step(self) -> None:
        """Go back one step."""
        if self.step_index > 0:
            self.step_index -= 1
            self.errors = []

    def _parse_comma_list(self, raw: str) -> list[str]:
        """Split a comma-separated string into a cleaned list."""
        return [s.strip() for s in raw.split(",") if s.strip()]

    def _build_agent(self) -> AgentDefinition:
        """Construct an AgentDefinition from the current form state."""
        return AgentDefinition(
            name=self.agent_name.strip().lower().replace(" ", "-"),
            role=self.agent_role.strip(),
            goal=self.agent_goal.strip(),
            traits=self.agent_traits.strip(),
            dispositions=self.agent_dispositions.strip(),
            guidelines=self.agent_guidelines.strip(),
            model_provider=self.agent_model_provider,
            model_name=self.agent_model_name,
            model_base_url=self.agent_model_base_url.strip() or None,
            system_prompt=self.agent_system_prompt.strip(),
            autonomy=self.agent_autonomy,
            skills=self._parse_comma_list(self.agent_skills),
            tools=self._parse_comma_list(self.agent_tools),
        )

    async def create_agent(self) -> None:
        """Validate and persist the new agent to the DB."""
        self.errors = []
        agent = self._build_agent()

        # Run validation
        data: dict[str, Any] = {
            "name": agent.name,
            "role": agent.role,
            "goal": agent.goal,
            "level": agent.level,
            "autonomy": agent.autonomy,
            "xp": agent.xp,
            "model_base_url": agent.model_base_url,
        }
        validation_errors = validate_agent_data(data)
        if validation_errors:
            self.errors = validation_errors
            return

        try:
            await asyncio.to_thread(save_agent, agent, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to save agent")
            self.errors.append("Failed to save agent. Check logs.")
            return

        self.created_agent_name = agent.name
        self.show_creator = False

        # Reload agents in ChatState so the new agent appears immediately
        try:
            from kaits.state.chat import ChatState

            chat_state = await self.get_state(ChatState)
            chat_state._agents = await asyncio.to_thread(load_all_agents_from_db, chat_state._db_path)
        except RuntimeError:
            pass  # get_state unavailable outside Reflex runtime (e.g. tests)

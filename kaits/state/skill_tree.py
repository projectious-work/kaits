"""Skill tree state — manages skill tree visualization (BACK-026)."""

from __future__ import annotations

import asyncio

import reflex as rx

from kaits.config import settings
from kaits.db import init_db, load_all_agents_from_db
from kaits.skill_tree import build_skill_node_dicts, get_skill_tree


class SkillTreeState(rx.State):
    """State for skill tree visualization."""

    # Name of the currently selected agent (empty = none selected)
    selected_agent_name: str = ""

    # Serialised skill nodes for the selected agent (updated on select)
    _skill_nodes: list[dict[str, str]] = []

    # Agent names available for the dropdown selector
    _agent_names: list[str] = []

    # DB path (injectable for tests)
    _db_path: str = settings.db_path

    # ---------------------------------------------------------------------------
    # Computed vars
    # ---------------------------------------------------------------------------

    @rx.var
    def skill_nodes(self) -> list[dict[str, str]]:
        """Skill nodes for the selected agent, with status (acquired/available/locked)."""
        return self._skill_nodes

    @rx.var
    def core_nodes(self) -> list[dict[str, str]]:
        """Skill nodes in the 'core' category."""
        return [n for n in self._skill_nodes if n.get("category") == "core"]

    @rx.var
    def advanced_nodes(self) -> list[dict[str, str]]:
        """Skill nodes in the 'advanced' category."""
        return [n for n in self._skill_nodes if n.get("category") == "advanced"]

    @rx.var
    def specialization_nodes(self) -> list[dict[str, str]]:
        """Skill nodes in the 'specialization' category."""
        return [n for n in self._skill_nodes if n.get("category") == "specialization"]

    @rx.var
    def has_agent_selected(self) -> bool:
        """True when an agent is selected."""
        return self.selected_agent_name != ""

    @rx.var
    def agent_name_options(self) -> list[str]:
        """Agent names for the dropdown selector."""
        return self._agent_names

    # ---------------------------------------------------------------------------
    # Event handlers
    # ---------------------------------------------------------------------------

    async def on_load(self) -> None:
        """Load agent names from DB on page mount."""
        await asyncio.to_thread(init_db, self._db_path)
        agents = await asyncio.to_thread(load_all_agents_from_db, self._db_path)
        self._agent_names = sorted(agents.keys())

    def select_agent(self, agent_name: str) -> None:
        """Load skill tree for an agent and rebuild the node list."""
        from kaits.db import load_all_agents_from_db  # avoid top-level circular risk

        agents: dict = {}
        try:
            import sqlite3

            conn = sqlite3.connect(self._db_path)
            conn.row_factory = sqlite3.Row
            agents = load_all_agents_from_db(self._db_path)
        finally:
            pass

        agent = agents.get(agent_name)
        if agent is None:
            self.selected_agent_name = ""
            self._skill_nodes = []
            return

        self.selected_agent_name = agent_name
        tree = get_skill_tree(agent.role)
        self._skill_nodes = build_skill_node_dicts(tree, agent.level, agent.skills)

    def deselect_agent(self) -> None:
        """Clear the agent selection."""
        self.selected_agent_name = ""
        self._skill_nodes = []

    # Explicit setter for the agent dropdown on_change
    def set_selected_agent_name(self, value: str) -> None:
        """Set selected agent from dropdown and rebuild skill nodes."""
        if value:
            self.select_agent(value)
        else:
            self.deselect_agent()

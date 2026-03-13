"""Agent definition loader — reads YAML agent configs from the agents/ directory."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class AgentDefinition:
    """An agent's complete definition, loaded from YAML."""

    name: str
    role: str
    level: str
    xp: int
    goal: str
    skills: list[str]
    system_prompt: str
    model_provider: str
    model_name: str
    model_base_url: str | None
    tools: list[str]
    autonomy: str


def load_agent(path: Path) -> AgentDefinition:
    """Load a single agent definition from a YAML file."""
    data: dict[str, Any] = yaml.safe_load(path.read_text())
    model: dict[str, str] = data.get("model", {})
    return AgentDefinition(
        name=data["name"],
        role=data["role"],
        level=data.get("level", "junior"),
        xp=data.get("xp", 0),
        goal=data["goal"],
        skills=data.get("skills", []),
        system_prompt=data.get("system_prompt", ""),
        model_provider=model.get("provider", "anthropic"),
        model_name=model.get("model", "claude-haiku-4-5-20251001"),
        model_base_url=model.get("base_url") or None,
        tools=data.get("tools", []),
        autonomy=data.get("autonomy", "supervised"),
    )


def load_all_agents(agents_dir: Path | None = None) -> dict[str, AgentDefinition]:
    """Load all agent definitions from the agents/ directory.

    Returns a dict keyed by agent name.
    """
    if agents_dir is None:
        agents_dir = Path(__file__).parent.parent / "agents"
    agents = {}
    for path in sorted(agents_dir.glob("*.yaml")):
        agent = load_agent(path)
        agents[agent.name] = agent
    return agents

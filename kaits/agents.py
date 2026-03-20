"""Agent definition — dataclass, YAML parsing, and validation."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

# Valid values for constrained fields.
VALID_LEVELS = ("junior", "mid", "senior", "principal")
VALID_AUTONOMY = ("supervised", "guided", "autonomous")
VALID_AGENT_CLASSES = ("automation", "subscription")


@dataclass
class AgentDefinition:
    """An agent's complete definition."""

    # Identity
    name: str
    role: str
    goal: str

    # RPG progression
    level: str = "junior"
    xp: int = 0

    # Capabilities
    skills: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    autonomy: str = "supervised"

    # Model configuration
    system_prompt: str = ""
    model_provider: str = "anthropic"
    model_name: str = "claude-haiku-4-5-20251001"
    model_base_url: str | None = None

    # Agent class (DEC-026): determines provider routing
    # "automation" — uses API providers (heartbeat, background work)
    # "subscription" — uses subscription provider (human-interactive, requires human presence)
    agent_class: str = "automation"

    # Organization (BACK-054)
    department: str = ""  # org unit, e.g. "engineering", "qa", "product"
    reports_to: str = ""  # agent name of direct manager

    # Free-text personality (DEC-019) — LLM-interpreted at runtime
    traits: str = ""  # tone, communication style, persona voice
    dispositions: str = ""  # cautiousness, creativity bias, risk tolerance
    guidelines: str = ""  # behavioural rules, constraints, preferences

    # Security sandbox (BACK-073)
    security_policy: str = ""  # policy name or JSON, empty = default for autonomy level

    # Capability profile (BACK-075) — JSON dict serialised in DB
    capability_scores: dict[str, float] = field(default_factory=dict)

    # Availability state machine (BACK-078)
    availability: str = "available"  # available | busy | returning | resting
    last_task_completed_at: str = ""  # ISO-8601 UTC timestamp, empty if never completed

    # Cascading degradation (BACK-079)
    degradation_level: int = 0  # 0=healthy, 1=degraded, 2=critical

    # DB identity (None before first persist)
    id: int | None = None


# Agent names must match this pattern: lowercase alphanumeric + hyphens, 1-63 chars.
_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{0,62}$")


def validate_agent_data(data: dict[str, Any]) -> list[str]:
    """Validate raw agent data dict. Returns a list of error strings (empty = valid)."""
    errors: list[str] = []
    for required in ("name", "role", "goal"):
        if not data.get(required):
            errors.append(f"Missing required field: {required}")
    name = data.get("name", "")
    if name and not _NAME_RE.fullmatch(name):
        errors.append("Name must contain only lowercase letters, digits, and hyphens (1-63 chars).")
    level = data.get("level", "junior")
    if level not in VALID_LEVELS:
        errors.append(f"Invalid level '{level}', must be one of {VALID_LEVELS}")
    autonomy = data.get("autonomy", "supervised")
    if autonomy not in VALID_AUTONOMY:
        errors.append(f"Invalid autonomy '{autonomy}', must be one of {VALID_AUTONOMY}")
    agent_class = data.get("agent_class", "automation")
    if agent_class not in VALID_AGENT_CLASSES:
        errors.append(f"Invalid agent_class '{agent_class}', must be one of {VALID_AGENT_CLASSES}")
    xp = data.get("xp", 0)
    if not isinstance(xp, int) or xp < 0:
        errors.append(f"xp must be a non-negative integer, got {xp!r}")
    base_url = data.get("model_base_url")
    if base_url:
        parsed = urlparse(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            errors.append("model_base_url must be a valid http or https URL.")
    return errors


def parse_agent_yaml(data: dict[str, Any]) -> AgentDefinition:
    """Parse a raw YAML dict into an AgentDefinition (no DB id)."""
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
        agent_class=data.get("agent_class", "automation"),
        department=data.get("department", ""),
        reports_to=data.get("reports_to", ""),
        traits=data.get("traits", ""),
        dispositions=data.get("dispositions", ""),
        guidelines=data.get("guidelines", ""),
        security_policy=data.get("security_policy", ""),
    )


def agent_to_yaml(agent: AgentDefinition) -> str:
    """Serialize an AgentDefinition to a YAML string (for export)."""
    d: dict[str, Any] = {
        "name": agent.name,
        "role": agent.role,
        "level": agent.level,
        "xp": agent.xp,
        "goal": agent.goal,
        "skills": agent.skills,
        "system_prompt": agent.system_prompt,
        "model": {
            "provider": agent.model_provider,
            "model": agent.model_name,
        },
        "tools": agent.tools,
        "autonomy": agent.autonomy,
        "agent_class": agent.agent_class,
    }
    if agent.department:
        d["department"] = agent.department
    if agent.reports_to:
        d["reports_to"] = agent.reports_to
    if agent.model_base_url:
        d["model"]["base_url"] = agent.model_base_url
    if agent.traits:
        d["traits"] = agent.traits
    if agent.dispositions:
        d["dispositions"] = agent.dispositions
    if agent.guidelines:
        d["guidelines"] = agent.guidelines
    if agent.security_policy:
        d["security_policy"] = agent.security_policy
    return yaml.dump(d, default_flow_style=False, sort_keys=False)


def agent_to_db_row(agent: AgentDefinition) -> dict[str, Any]:
    """Convert an AgentDefinition to a dict suitable for DB insertion."""
    return {
        "name": agent.name,
        "role": agent.role,
        "goal": agent.goal,
        "level": agent.level,
        "xp": agent.xp,
        "skills": json.dumps(agent.skills),
        "tools": json.dumps(agent.tools),
        "autonomy": agent.autonomy,
        "agent_class": agent.agent_class,
        "system_prompt": agent.system_prompt,
        "model_provider": agent.model_provider,
        "model_name": agent.model_name,
        "model_base_url": agent.model_base_url,
        "department": agent.department,
        "reports_to": agent.reports_to,
        "traits": agent.traits,
        "dispositions": agent.dispositions,
        "guidelines": agent.guidelines,
        "security_policy": agent.security_policy,
        "capability_scores": json.dumps(agent.capability_scores),
        "degradation_level": agent.degradation_level,
    }


def agent_from_db_row(row: Any) -> AgentDefinition:
    """Construct an AgentDefinition from a sqlite3.Row."""
    row_dict = dict(row)
    raw_scores = row_dict.get("capability_scores", "{}")
    try:
        capability_scores: dict[str, float] = json.loads(raw_scores) if raw_scores else {}
    except (json.JSONDecodeError, TypeError):
        capability_scores = {}
    return AgentDefinition(
        id=row_dict["id"],
        name=row_dict["name"],
        role=row_dict["role"],
        goal=row_dict["goal"],
        level=row_dict["level"],
        xp=row_dict["xp"],
        skills=json.loads(row_dict["skills"]),
        tools=json.loads(row_dict["tools"]),
        autonomy=row_dict["autonomy"],
        agent_class=row_dict.get("agent_class", "automation"),
        department=row_dict.get("department", ""),
        reports_to=row_dict.get("reports_to", ""),
        system_prompt=row_dict["system_prompt"],
        model_provider=row_dict["model_provider"],
        model_name=row_dict["model_name"],
        model_base_url=row_dict["model_base_url"],
        traits=row_dict["traits"],
        dispositions=row_dict["dispositions"],
        guidelines=row_dict["guidelines"],
        security_policy=row_dict.get("security_policy", ""),
        capability_scores=capability_scores,
        availability=row_dict.get("availability", "available"),
        last_task_completed_at=row_dict.get("last_task_completed_at") or "",
        degradation_level=int(row_dict.get("degradation_level") or 0),
    )


# ---------------------------------------------------------------------------
# Legacy YAML file loaders (used for import / seeding)
# ---------------------------------------------------------------------------


def load_agent(path: Path) -> AgentDefinition:
    """Load a single agent definition from a YAML file."""
    data: dict[str, Any] = yaml.safe_load(path.read_text())
    return parse_agent_yaml(data)


def load_all_agents(agents_dir: Path | None = None) -> dict[str, AgentDefinition]:
    """Load all agent definitions from the agents/ directory.

    Returns a dict keyed by agent name.
    """
    if agents_dir is None:
        agents_dir = Path(__file__).parent / "data" / "agents"
    agents = {}
    for path in sorted(agents_dir.glob("*.yaml")):
        agent = load_agent(path)
        agents[agent.name] = agent
    return agents

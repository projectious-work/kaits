"""Company profile — organizational context injected into agent system prompts (BACK-056).

Provides company identity (name, mission, departments) that agents use to
understand their organizational context. Loaded from a YAML config file
or constructed programmatically.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).parent / "data" / "company.yaml"


@dataclass
class CompanyProfile:
    """The virtual company's identity and structure."""

    name: str = ""
    mission: str = ""
    departments: list[str] = field(default_factory=list)
    description: str = ""

    def is_configured(self) -> bool:
        """Return True if any meaningful profile data is set."""
        return bool(self.name or self.mission)

    def to_prompt_section(self) -> str:
        """Build a system prompt section describing the company context."""
        if not self.is_configured():
            return ""
        parts = ["\n\n## Company Context\n"]
        if self.name:
            parts.append(f"You work at **{self.name}**.")
        if self.mission:
            parts.append(f"\nMission: {self.mission}")
        if self.description:
            parts.append(f"\n{self.description}")
        if self.departments:
            dept_list = ", ".join(self.departments)
            parts.append(f"\nDepartments: {dept_list}")
        return "\n".join(parts)


def validate_company_data(data: dict[str, Any]) -> list[str]:
    """Validate raw company profile data. Returns error strings."""
    errors: list[str] = []
    if not data.get("name", "").strip():
        errors.append("Company name is required.")
    return errors


def company_from_yaml(data: dict[str, Any]) -> CompanyProfile:
    """Parse a YAML dict into a CompanyProfile."""
    return CompanyProfile(
        name=data.get("name", ""),
        mission=data.get("mission", ""),
        departments=data.get("departments", []),
        description=data.get("description", ""),
    )


def company_to_yaml(profile: CompanyProfile) -> str:
    """Serialize a CompanyProfile to YAML."""
    d: dict[str, Any] = {}
    if profile.name:
        d["name"] = profile.name
    if profile.mission:
        d["mission"] = profile.mission
    if profile.departments:
        d["departments"] = profile.departments
    if profile.description:
        d["description"] = profile.description
    return yaml.dump(d, default_flow_style=False, sort_keys=False)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_profile = CompanyProfile()


def get_company_profile() -> CompanyProfile:
    """Return the current company profile singleton."""
    return _profile


def set_company_profile(profile: CompanyProfile) -> None:
    """Replace the current company profile singleton."""
    global _profile
    _profile = profile


def load_company_profile(config_path: Path | None = None) -> CompanyProfile:
    """Load company profile from YAML. Returns empty profile if file not found."""
    path = config_path or DEFAULT_CONFIG_PATH
    if not path.exists():
        return _profile
    try:
        data: dict[str, Any] = yaml.safe_load(path.read_text()) or {}
        profile = company_from_yaml(data)
        set_company_profile(profile)
        return profile
    except Exception:
        logger.warning("Failed to load company profile from %s", path, exc_info=True)
        return _profile

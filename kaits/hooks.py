"""Lifecycle hooks — trigger-based process enforcement (BACK-053)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from kaits.event_log import EVENT_TRIGGER_FIRED, append_event

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# TriggerDefinition
# ---------------------------------------------------------------------------


@dataclass
class TriggerDefinition:
    """A named trigger loaded from YAML."""

    name: str  # "/release", "/quality-gate"
    description: str  # human-readable purpose
    keywords: list[str]  # for agent suggestion matching
    process_ref: str  # path to process doc, e.g. "context/processes/release.md"
    enabled: bool = True


# ---------------------------------------------------------------------------
# TriggerActivation
# ---------------------------------------------------------------------------


@dataclass
class TriggerActivation:
    """Runtime record of a trigger being fired."""

    trigger_name: str
    task_id: int | None = None
    activated_by: str = "human"  # "human", "agent-suggested", "task-assigned"
    agent_name: str = ""
    timestamp: str = ""  # set on creation


# ---------------------------------------------------------------------------
# TriggerRegistry
# ---------------------------------------------------------------------------


class TriggerRegistry:
    """Registry of trigger definitions."""

    def __init__(self) -> None:
        self._triggers: dict[str, TriggerDefinition] = {}

    def register(self, trigger: TriggerDefinition) -> None:
        """Register a trigger definition."""
        self._triggers[trigger.name] = trigger

    def unregister(self, name: str) -> None:
        """Remove a trigger by name."""
        self._triggers.pop(name, None)

    def get(self, name: str) -> TriggerDefinition | None:
        """Get a trigger by name."""
        return self._triggers.get(name)

    def list_all(self) -> list[TriggerDefinition]:
        """List all registered triggers, sorted by name."""
        return sorted(self._triggers.values(), key=lambda t: t.name)

    def find_by_keywords(self, text: str) -> list[TriggerDefinition]:
        """Find triggers whose keywords appear in the given text."""
        text_lower = text.lower()
        matches = []
        for trigger in self._triggers.values():
            if not trigger.enabled:
                continue
            if any(kw.lower() in text_lower for kw in trigger.keywords):
                matches.append(trigger)
        return matches


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_registry = TriggerRegistry()


def get_trigger_registry() -> TriggerRegistry:
    """Return the module-level trigger registry singleton."""
    return _registry


def register_trigger(trigger: TriggerDefinition) -> None:
    """Register a trigger in the module-level registry."""
    _registry.register(trigger)


# ---------------------------------------------------------------------------
# YAML loading
# ---------------------------------------------------------------------------


def validate_trigger_data(data: dict[str, Any]) -> list[str]:
    """Validate trigger data. Returns list of errors."""
    errors: list[str] = []
    if not data.get("name", "").strip():
        errors.append("Missing required field: name")
    if not data.get("description", "").strip():
        errors.append("Missing required field: description")
    if not data.get("process_ref", "").strip():
        errors.append("Missing required field: process_ref")
    return errors


def trigger_from_yaml(data: dict[str, Any]) -> TriggerDefinition:
    """Parse a trigger from a YAML dict."""
    return TriggerDefinition(
        name=data["name"],
        description=data["description"],
        keywords=data.get("keywords", []),
        process_ref=data["process_ref"],
        enabled=data.get("enabled", True),
    )


def load_triggers_from_dir(triggers_dir: Path) -> int:
    """Load trigger definitions from YAML files in a directory. Returns count loaded."""
    count = 0
    for path in sorted(triggers_dir.glob("*.yaml")):
        try:
            raw: dict[str, Any] = yaml.safe_load(path.read_text())
            errors = validate_trigger_data(raw)
            if errors:
                logger.warning("Skipping invalid trigger %s: %s", path.name, errors)
                continue
            trigger = trigger_from_yaml(raw)
            _registry.register(trigger)
            count += 1
        except Exception:
            logger.warning("Failed to load trigger from %s", path.name, exc_info=True)
    return count


# ---------------------------------------------------------------------------
# Activation
# ---------------------------------------------------------------------------


def activate_trigger(
    trigger_name: str,
    activated_by: str = "human",
    task_id: int | None = None,
    agent_name: str = "",
    db_path: str = "kaits.db",
) -> TriggerActivation | None:
    """Activate a trigger. Logs EVENT_TRIGGER_FIRED. Returns activation or None if trigger not found."""
    trigger = _registry.get(trigger_name)
    if trigger is None:
        logger.warning("activate_trigger: unknown trigger %r", trigger_name)
        return None

    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    activation = TriggerActivation(
        trigger_name=trigger_name,
        task_id=task_id,
        activated_by=activated_by,
        agent_name=agent_name,
        timestamp=timestamp,
    )

    append_event(
        EVENT_TRIGGER_FIRED,
        source=activated_by or "human",
        task_id=task_id,
        agent_id=agent_name,
        payload={
            "trigger_name": trigger_name,
            "process_ref": trigger.process_ref,
            "activated_by": activated_by,
            "agent_name": agent_name,
            "timestamp": timestamp,
        },
        db_path=db_path,
    )

    return activation


# ---------------------------------------------------------------------------
# Catalog for system prompt injection
# ---------------------------------------------------------------------------


def build_trigger_catalog() -> str:
    """Build the trigger catalog text for system prompt injection.

    Returns markdown text listing all enabled triggers with descriptions and keywords.
    Returns an empty string when no triggers are registered.
    """
    enabled = [t for t in _registry.list_all() if t.enabled]
    if not enabled:
        return ""

    lines: list[str] = ["[TRIGGER CATALOG]", "Available lifecycle triggers:"]
    for t in enabled:
        kw_str = ", ".join(t.keywords) if t.keywords else "(none)"
        lines.append(f"- **{t.name}**: {t.description} (keywords: {kw_str})")
    lines.append(
        "\nWhen a task description matches a trigger's keywords, suggest activating it. "
        "Triggers enforce process compliance via the process watchdog."
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Convenience re-exports from event_log (used by tests importing from hooks)
# ---------------------------------------------------------------------------

__all__ = [
    "TriggerActivation",
    "TriggerDefinition",
    "TriggerRegistry",
    "activate_trigger",
    "build_trigger_catalog",
    "get_trigger_registry",
    "load_triggers_from_dir",
    "register_trigger",
    "trigger_from_yaml",
    "validate_trigger_data",
]

"""Process templates — named step sequences that generate child task chains (BACK-055).

A process template defines a workflow as an ordered list of steps. Each step
specifies a target role (resolved to an agent via department routing at apply
time), a description, and whether human review is required.

Applying a template to a parent task creates child tasks for each step, linked
via parent_id, with targets resolved through the department routing system.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from kaits.agents import AgentDefinition
from kaits.routing import resolve_task_target
from kaits.tasks import TaskDefinition

logger = logging.getLogger(__name__)

VALID_CATEGORIES = ("development", "research", "operations")


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class ProcessStep:
    """A single step in a process template."""

    name: str
    description: str
    target_role: str  # department or role keyword, resolved at apply time
    expected_duration: str = ""
    requires_review: bool = False
    handoff_notes: str = ""


@dataclass
class ProcessTemplate:
    """A named sequence of process steps."""

    name: str  # slug-style, e.g. "feature-development"
    description: str
    category: str  # "development" | "research" | "operations"
    steps: list[ProcessStep] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)


@dataclass
class TemplateApplication:
    """Result of applying a template to a parent task."""

    parent_task_id: int
    template_name: str
    child_tasks: list[TaskDefinition]
    unresolved_targets: list[str]


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


class TemplateRegistry:
    """In-memory registry of process templates."""

    def __init__(self) -> None:
        self._templates: dict[str, ProcessTemplate] = {}

    def register(self, template: ProcessTemplate) -> None:
        self._templates[template.name] = template

    def get(self, name: str) -> ProcessTemplate | None:
        return self._templates.get(name)

    def list_all(self) -> list[ProcessTemplate]:
        return sorted(self._templates.values(), key=lambda t: t.name)

    def list_by_category(self, category: str) -> list[ProcessTemplate]:
        return [t for t in self.list_all() if t.category == category]


_registry = TemplateRegistry()


def get_template_registry() -> TemplateRegistry:
    return _registry


def register_template(template: ProcessTemplate) -> None:
    _registry.register(template)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def validate_step_data(data: dict[str, Any], step_index: int) -> list[str]:
    """Validate a single step dict. Returns error strings."""
    errors: list[str] = []
    prefix = f"Step {step_index + 1}"
    if not data.get("name", "").strip():
        errors.append(f"{prefix}: name is required.")
    if not data.get("description", "").strip():
        errors.append(f"{prefix}: description is required.")
    if not data.get("target_role", "").strip():
        errors.append(f"{prefix}: target_role is required.")
    return errors


def validate_template_data(data: dict[str, Any]) -> list[str]:
    """Validate a raw template dict. Returns error strings."""
    errors: list[str] = []
    if not data.get("name", "").strip():
        errors.append("Template name is required.")
    if not data.get("description", "").strip():
        errors.append("Template description is required.")
    category = data.get("category", "")
    if category not in VALID_CATEGORIES:
        errors.append(f"Invalid category '{category}', must be one of {VALID_CATEGORIES}")
    steps = data.get("steps", [])
    if not steps:
        errors.append("At least one step is required.")
    for i, step in enumerate(steps):
        errors.extend(validate_step_data(step, i))
    return errors


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def step_from_dict(data: dict[str, Any]) -> ProcessStep:
    """Parse a dict into a ProcessStep."""
    return ProcessStep(
        name=data["name"],
        description=data["description"],
        target_role=data["target_role"],
        expected_duration=data.get("expected_duration", ""),
        requires_review=bool(data.get("requires_review", False)),
        handoff_notes=data.get("handoff_notes", ""),
    )


def template_from_yaml(data: dict[str, Any]) -> ProcessTemplate:
    """Parse a raw YAML dict into a ProcessTemplate."""
    steps = [step_from_dict(s) for s in data.get("steps", [])]
    return ProcessTemplate(
        name=data["name"],
        description=data["description"],
        category=data["category"],
        steps=steps,
        tags=data.get("tags", []),
    )


def load_templates_from_dir(templates_dir: Path) -> int:
    """Load all template YAML files from a directory. Returns count loaded."""
    if not templates_dir.exists():
        return 0
    count = 0
    for path in sorted(templates_dir.glob("*.yaml")):
        try:
            data: dict[str, Any] = yaml.safe_load(path.read_text())
            errors = validate_template_data(data)
            if errors:
                logger.warning("Skipping invalid template %s: %s", path.name, errors)
                continue
            template = template_from_yaml(data)
            register_template(template)
            count += 1
        except Exception:
            logger.warning("Failed to parse template %s", path.name, exc_info=True)
    return count


# ---------------------------------------------------------------------------
# Template application
# ---------------------------------------------------------------------------


def apply_template(
    parent_task: TaskDefinition,
    template: ProcessTemplate,
    agents: dict[str, AgentDefinition],
    source: str = "human",
) -> TemplateApplication:
    """Apply a process template to a parent task, generating child tasks.

    Returns a TemplateApplication with child tasks (not yet persisted) and
    a list of target roles that could not be resolved to agents.
    """
    children: list[TaskDefinition] = []
    unresolved: list[str] = []
    total = len(template.steps)

    for i, step in enumerate(template.steps):
        resolved = resolve_task_target(step.target_role, agents)
        # Detect unresolved: resolve returned input unchanged and it's not an agent name
        if resolved == step.target_role and resolved not in agents:
            unresolved.append(step.target_role)

        child = TaskDefinition(
            title=f"[{i + 1}/{total}] {step.name}",
            goal=step.description,
            description=step.description,
            context=step.handoff_notes,
            acceptance_criteria=f"Review required: {'yes' if step.requires_review else 'no'}",
            source=source,
            target=resolved,
            parent_id=parent_task.id,
            project_id=parent_task.project_id,
            priority=parent_task.priority,
            status="ready" if i == 0 else "draft",
            requires_human_review=step.requires_review,
        )
        children.append(child)

    return TemplateApplication(
        parent_task_id=parent_task.id or 0,
        template_name=template.name,
        child_tasks=children,
        unresolved_targets=unresolved,
    )

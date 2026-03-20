"""Pydantic request/response schemas for the kaits REST API (BACK-070).

Each schema maps 1:1 to the corresponding dataclass in kaits, but uses Pydantic
for automatic validation, serialization, and OpenAPI documentation.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Agent schemas
# ---------------------------------------------------------------------------


class AgentResponse(BaseModel):
    """Agent read model."""

    id: int | None = None
    name: str
    role: str
    goal: str
    level: str
    xp: int
    skills: list[str]
    tools: list[str]
    autonomy: str
    system_prompt: str
    model_provider: str
    model_name: str
    model_base_url: str | None
    agent_class: str
    department: str
    reports_to: str
    traits: str
    dispositions: str
    guidelines: str


class AgentCreateRequest(BaseModel):
    """Payload for creating a new agent."""

    name: str
    role: str
    goal: str
    level: str = "junior"
    xp: int = 0
    skills: list[str] = []
    tools: list[str] = []
    autonomy: str = "supervised"
    system_prompt: str = ""
    model_provider: str = "anthropic"
    model_name: str = "claude-haiku-4-5-20251001"
    model_base_url: str | None = None
    agent_class: str = "automation"
    department: str = ""
    reports_to: str = ""
    traits: str = ""
    dispositions: str = ""
    guidelines: str = ""


class AgentUpdateRequest(BaseModel):
    """Payload for updating an existing agent. All fields optional."""

    role: str | None = None
    goal: str | None = None
    level: str | None = None
    xp: int | None = None
    skills: list[str] | None = None
    tools: list[str] | None = None
    autonomy: str | None = None
    system_prompt: str | None = None
    model_provider: str | None = None
    model_name: str | None = None
    model_base_url: str | None = None
    agent_class: str | None = None
    department: str | None = None
    reports_to: str | None = None
    traits: str | None = None
    dispositions: str | None = None
    guidelines: str | None = None


# ---------------------------------------------------------------------------
# Task schemas
# ---------------------------------------------------------------------------


class TaskResponse(BaseModel):
    """Task read model."""

    id: int | None = None
    title: str
    goal: str
    description: str
    acceptance_criteria: str
    context: str
    source: str
    target: str
    requires_human_review: bool
    priority: str
    status: str
    triggers: str
    parent_id: int | None
    project_id: int | None
    created_at: str
    updated_at: str


class TaskCreateRequest(BaseModel):
    """Payload for creating a new task."""

    title: str
    goal: str
    description: str = ""
    acceptance_criteria: str = ""
    context: str = ""
    source: str = ""
    target: str = ""
    requires_human_review: bool = False
    priority: str = "medium"
    status: str = "draft"
    triggers: str = ""
    parent_id: int | None = None
    project_id: int | None = None


class TaskUpdateRequest(BaseModel):
    """Payload for updating an existing task. All fields optional."""

    title: str | None = None
    goal: str | None = None
    description: str | None = None
    acceptance_criteria: str | None = None
    context: str | None = None
    source: str | None = None
    target: str | None = None
    requires_human_review: bool | None = None
    priority: str | None = None
    status: str | None = None
    triggers: str | None = None
    parent_id: int | None = None
    project_id: int | None = None


# ---------------------------------------------------------------------------
# Project schemas
# ---------------------------------------------------------------------------


class ProjectResponse(BaseModel):
    """Project read model."""

    id: int | None = None
    name: str
    goal: str
    description: str
    repo_url: str
    status: str
    owner: str
    triggers: str
    budget_cap_usd: float
    created_at: str
    updated_at: str


class ProjectCreateRequest(BaseModel):
    """Payload for creating a new project."""

    name: str
    goal: str
    description: str = ""
    repo_url: str = ""
    status: str = "active"
    owner: str = ""
    triggers: str = ""
    budget_cap_usd: float = 0.0


class ProjectUpdateRequest(BaseModel):
    """Payload for updating an existing project. All fields optional."""

    name: str | None = None
    goal: str | None = None
    description: str | None = None
    repo_url: str | None = None
    status: str | None = None
    owner: str | None = None
    triggers: str | None = None
    budget_cap_usd: float | None = None


# ---------------------------------------------------------------------------
# Event schemas
# ---------------------------------------------------------------------------


class EventResponse(BaseModel):
    """Event log entry read model."""

    id: int | None = None
    event_type: str
    source: str
    agent_id: str
    task_id: int | None
    payload: dict[str, Any]
    timestamp: str


# ---------------------------------------------------------------------------
# Budget schemas
# ---------------------------------------------------------------------------


class BudgetSummaryResponse(BaseModel):
    """Aggregated budget across all agents."""

    total_usd: float
    call_count: int
    input_tokens: int
    output_tokens: int
    per_agent: dict[str, float]


class AgentBudgetResponse(BaseModel):
    """Per-agent budget breakdown."""

    agent: str
    total_usd: float
    call_count: int
    input_tokens: int
    output_tokens: int


# ---------------------------------------------------------------------------
# Error schema
# ---------------------------------------------------------------------------


class ErrorResponse(BaseModel):
    """Structured error response."""

    detail: str

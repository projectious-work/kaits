"""Agent CRUD routes for the kaits REST API (BACK-070)."""

import logging

from fastapi import APIRouter, HTTPException, Request

from kaits.api.schemas import AgentCreateRequest, AgentResponse, AgentUpdateRequest, ErrorResponse
from kaits.services import create_agent, get_agent, list_agents, remove_agent, update_agent

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])


def _agent_response(agent) -> AgentResponse:
    """Convert an AgentDefinition to an AgentResponse schema."""
    return AgentResponse(
        id=agent.id,
        name=agent.name,
        role=agent.role,
        goal=agent.goal,
        level=agent.level,
        xp=agent.xp,
        skills=agent.skills,
        tools=agent.tools,
        autonomy=agent.autonomy,
        system_prompt=agent.system_prompt,
        model_provider=agent.model_provider,
        model_name=agent.model_name,
        model_base_url=agent.model_base_url,
        agent_class=agent.agent_class,
        department=agent.department,
        reports_to=agent.reports_to,
        traits=agent.traits,
        dispositions=agent.dispositions,
        guidelines=agent.guidelines,
    )


@router.get("", response_model=list[AgentResponse])
async def get_agents(request: Request) -> list[AgentResponse]:
    """List all agents."""
    db_path: str = request.app.state.db_path
    agents = list_agents(db_path)
    return [_agent_response(a) for a in agents]


@router.get("/{name}", response_model=AgentResponse, responses={404: {"model": ErrorResponse}})
async def get_agent_by_name(name: str, request: Request) -> AgentResponse:
    """Get a single agent by name."""
    db_path: str = request.app.state.db_path
    agent = get_agent(name, db_path)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Agent '{name}' not found.")
    return _agent_response(agent)


@router.post("", response_model=AgentResponse, status_code=201, responses={422: {"model": ErrorResponse}})
async def create_agent_endpoint(body: AgentCreateRequest, request: Request) -> AgentResponse:
    """Create a new agent."""
    db_path: str = request.app.state.db_path
    try:
        agent = create_agent(body.model_dump(), db_path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _agent_response(agent)


@router.put(
    "/{name}",
    response_model=AgentResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def update_agent_endpoint(name: str, body: AgentUpdateRequest, request: Request) -> AgentResponse:
    """Update an existing agent."""
    db_path: str = request.app.state.db_path
    try:
        agent = update_agent(name, body.model_dump(exclude_none=True), db_path)
    except ValueError as exc:
        detail = str(exc)
        if "not found" in detail:
            raise HTTPException(status_code=404, detail=detail) from exc
        raise HTTPException(status_code=422, detail=detail) from exc
    return _agent_response(agent)


@router.delete("/{name}", status_code=204, responses={404: {"model": ErrorResponse}})
async def delete_agent_endpoint(name: str, request: Request) -> None:
    """Delete an agent by name."""
    db_path: str = request.app.state.db_path
    deleted = remove_agent(name, db_path)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Agent '{name}' not found.")

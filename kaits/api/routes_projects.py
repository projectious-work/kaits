"""Project CRUD routes for the kaits REST API (BACK-070)."""

import logging

from fastapi import APIRouter, HTTPException, Request

from kaits.api.schemas import ErrorResponse, ProjectCreateRequest, ProjectResponse, ProjectUpdateRequest
from kaits.services import create_project, get_project, list_projects, remove_project, update_project

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


def _project_response(project) -> ProjectResponse:
    """Convert a ProjectDefinition to a ProjectResponse schema."""
    return ProjectResponse(
        id=project.id,
        name=project.name,
        goal=project.goal,
        description=project.description,
        repo_url=project.repo_url,
        status=project.status,
        owner=project.owner,
        triggers=project.triggers,
        budget_cap_usd=project.budget_cap_usd,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.get("", response_model=list[ProjectResponse])
async def get_projects(request: Request) -> list[ProjectResponse]:
    """List all projects."""
    db_path: str = request.app.state.db_path
    return [_project_response(p) for p in list_projects(db_path)]


@router.get("/{project_id}", response_model=ProjectResponse, responses={404: {"model": ErrorResponse}})
async def get_project_by_id(project_id: int, request: Request) -> ProjectResponse:
    """Get a single project by ID."""
    db_path: str = request.app.state.db_path
    project = get_project(project_id, db_path)
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")
    return _project_response(project)


@router.post("", response_model=ProjectResponse, status_code=201, responses={422: {"model": ErrorResponse}})
async def create_project_endpoint(body: ProjectCreateRequest, request: Request) -> ProjectResponse:
    """Create a new project."""
    db_path: str = request.app.state.db_path
    try:
        project = create_project(body.model_dump(), db_path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _project_response(project)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def update_project_endpoint(project_id: int, body: ProjectUpdateRequest, request: Request) -> ProjectResponse:
    """Update an existing project."""
    db_path: str = request.app.state.db_path
    try:
        project = update_project(project_id, body.model_dump(exclude_none=True), db_path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")
    return _project_response(project)


@router.delete("/{project_id}", status_code=204, responses={404: {"model": ErrorResponse}})
async def delete_project_endpoint(project_id: int, request: Request) -> None:
    """Delete a project by ID."""
    db_path: str = request.app.state.db_path
    deleted = remove_project(project_id, db_path)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")

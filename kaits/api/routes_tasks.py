"""Task CRUD routes for the kaits REST API (BACK-070, BACK-077)."""

import logging

from fastapi import APIRouter, HTTPException, Query, Request

from kaits.api.schemas import ErrorResponse, TaskCreateRequest, TaskResponse, TaskUpdateRequest
from kaits.services import (
    create_task,
    get_task,
    get_task_agent_fit,
    get_task_candidates,
    list_tasks,
    remove_task,
    update_task,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _task_response(task) -> TaskResponse:
    """Convert a TaskDefinition to a TaskResponse schema."""
    return TaskResponse(
        id=task.id,
        title=task.title,
        goal=task.goal,
        description=task.description,
        acceptance_criteria=task.acceptance_criteria,
        context=task.context,
        source=task.source,
        target=task.target,
        requires_human_review=task.requires_human_review,
        priority=task.priority,
        status=task.status,
        triggers=task.triggers,
        parent_id=task.parent_id,
        project_id=task.project_id,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.get("", response_model=list[TaskResponse])
async def get_tasks(
    request: Request,
    status: str | None = Query(default=None),
    target: str | None = Query(default=None),
    project_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
) -> list[TaskResponse]:
    """List tasks with optional filters."""
    db_path: str = request.app.state.db_path
    tasks = list_tasks(status=status, target=target, project_id=project_id, db_path=db_path)
    return [_task_response(t) for t in tasks[:limit]]


@router.get("/{task_id}", response_model=TaskResponse, responses={404: {"model": ErrorResponse}})
async def get_task_by_id(task_id: int, request: Request) -> TaskResponse:
    """Get a single task by ID."""
    db_path: str = request.app.state.db_path
    task = get_task(task_id, db_path)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found.")
    return _task_response(task)


@router.post("", response_model=TaskResponse, status_code=201, responses={422: {"model": ErrorResponse}})
async def create_task_endpoint(body: TaskCreateRequest, request: Request) -> TaskResponse:
    """Create a new task."""
    db_path: str = request.app.state.db_path
    try:
        task = create_task(body.model_dump(), db_path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _task_response(task)


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def update_task_endpoint(task_id: int, body: TaskUpdateRequest, request: Request) -> TaskResponse:
    """Update an existing task."""
    db_path: str = request.app.state.db_path
    try:
        task = update_task(task_id, body.model_dump(exclude_none=True), db_path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found.")
    return _task_response(task)


@router.delete("/{task_id}", status_code=204, responses={404: {"model": ErrorResponse}})
async def delete_task_endpoint(task_id: int, request: Request) -> None:
    """Delete a task by ID."""
    db_path: str = request.app.state.db_path
    deleted = remove_task(task_id, db_path)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found.")


# ---------------------------------------------------------------------------
# Assignment / fit scoring endpoints (BACK-077)
# ---------------------------------------------------------------------------


@router.get("/{task_id}/candidates", responses={404: {"model": ErrorResponse}})
async def get_task_candidates_endpoint(task_id: int, request: Request) -> dict:
    """Get agents ranked by fit score for a task.

    Returns a dict with task_name, requirement_scores, and a candidates list,
    each entry containing name, role, fit_score, capability_scores, thumbnail_points,
    and per_dimension breakdown.
    """
    db_path: str = request.app.state.db_path
    try:
        result = get_task_candidates(task_id, db_path)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return result


@router.get("/{task_id}/fit/{agent_name}", responses={404: {"model": ErrorResponse}})
async def get_task_agent_fit_endpoint(task_id: int, agent_name: str, request: Request) -> dict:
    """Get detailed fit breakdown for a specific agent-task pair.

    Returns fit_score and per_dimension dict mapping each dimension to
    {agent, task, coverage} values.
    """
    db_path: str = request.app.state.db_path
    try:
        result = get_task_agent_fit(task_id, agent_name, db_path)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return result

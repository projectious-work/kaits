"""Event log routes for the kaits REST API (BACK-070)."""

import logging

from fastapi import APIRouter, Query, Request

from kaits.api.schemas import EventResponse
from kaits.services import list_events

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=list[EventResponse])
async def get_events(
    request: Request,
    since: str | None = Query(default=None, description="ISO-8601 timestamp; return events after this point"),
    event_type: str | None = Query(default=None, description="Filter to a specific event type"),
    limit: int = Query(default=50, ge=1, le=500),
) -> list[EventResponse]:
    """List recent events with optional filters."""
    db_path: str = request.app.state.db_path
    events = list_events(since=since, event_type=event_type, limit=limit, db_path=db_path)
    return [
        EventResponse(
            id=e.id,
            event_type=e.event_type,
            source=e.source,
            agent_id=e.agent_id,
            task_id=e.task_id,
            payload=e.payload,
            timestamp=e.timestamp,
        )
        for e in events
    ]

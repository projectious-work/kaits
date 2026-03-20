"""Budget routes for the kaits REST API (BACK-070)."""

import logging

from fastapi import APIRouter, Request

from kaits.api.schemas import AgentBudgetResponse, BudgetSummaryResponse
from kaits.services import get_agent_budget, get_budget_summary

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/budget", tags=["budget"])


@router.get("/summary", response_model=BudgetSummaryResponse)
async def budget_summary(request: Request) -> BudgetSummaryResponse:
    """Get overall budget summary across all agents."""
    db_path: str = request.app.state.db_path
    data = get_budget_summary(db_path)
    return BudgetSummaryResponse(**data)


@router.get("/agent/{name}", response_model=AgentBudgetResponse)
async def agent_budget(name: str, request: Request) -> AgentBudgetResponse:
    """Get per-agent budget breakdown."""
    db_path: str = request.app.state.db_path
    data = get_agent_budget(name, db_path)
    return AgentBudgetResponse(**data)

"""Assignment state — task-agent fit overlay and candidate ranking (BACK-077).

Driven by the Dispatch pentagon overlay mechanic (§3.2 of dispatch-game-research.md):
when a task is selected for assignment the state loads its requirement profile, scores
every agent in the roster, and exposes ranked candidates for the UI.  A second selection
step (select_candidate) activates the detailed overlay view.
"""

from __future__ import annotations

import asyncio
import logging

import reflex as rx

from kaits.config import settings

logger = logging.getLogger(__name__)


class AssignmentState(rx.State):
    """State for the task-agent fit overlay and candidate ranking (BACK-077)."""

    # Currently selected task for assignment
    _selected_task_id: int = 0
    _selected_task_name: str = ""
    _task_requirement_scores: dict[str, float] = {}

    # Candidate agents sorted by fit score descending.
    # Each entry: {name, role, fit_score, capability_scores, radar_points}
    _candidates: list[dict] = []

    # Currently selected candidate for the detailed overlay view
    _overlay_agent_name: str = ""

    # DB path (mirrors pattern from TaskState)
    _db_path: str = settings.db_path

    # -----------------------------------------------------------------------
    # Computed vars
    # -----------------------------------------------------------------------

    @rx.var
    def candidates(self) -> list[dict]:
        """Ranked candidate list for the UI."""
        return self._candidates

    @rx.var
    def has_task_selected(self) -> bool:
        """Whether a task has been selected for assignment."""
        return self._selected_task_id != 0

    @rx.var
    def selected_task_name(self) -> str:
        """Name of the task being assigned."""
        return self._selected_task_name

    @rx.var
    def task_radar_points(self) -> str:
        """SVG polygon points string for the task requirement profile (120px chart)."""
        from kaits.capabilities import DIMENSIONS
        from kaits.components.radar_chart import radar_polygon_points

        scores = [self._task_requirement_scores.get(d, 0.0) for d in DIMENSIONS]
        cx = 60.0
        cy = 60.0
        radius = cx - 18.0  # matches label_margin=18 in radar_chart_overlay
        return radar_polygon_points(scores, cx, cy, radius)

    @rx.var
    def overlay_agent_name(self) -> str:
        """Name of the agent currently shown in the overlay detail view."""
        return self._overlay_agent_name

    @rx.var
    def overlay_agent_points(self) -> str:
        """SVG polygon points string for the selected candidate (200px chart)."""
        from kaits.capabilities import DIMENSIONS
        from kaits.components.radar_chart import radar_polygon_points

        if not self._overlay_agent_name:
            return ""
        for c in self._candidates:
            if c.get("name") == self._overlay_agent_name:
                scores = [c.get("capability_scores", {}).get(d, 0.5) for d in DIMENSIONS]
                cx = 100.0
                cy = 100.0
                radius = cx - 18.0
                return radar_polygon_points(scores, cx, cy, radius)
        return ""

    @rx.var
    def overlay_task_points(self) -> str:
        """SVG polygon points string for task requirements in the overlay (200px chart)."""
        from kaits.capabilities import DIMENSIONS
        from kaits.components.radar_chart import radar_polygon_points

        scores = [self._task_requirement_scores.get(d, 0.0) for d in DIMENSIONS]
        cx = 100.0
        cy = 100.0
        radius = cx - 18.0
        return radar_polygon_points(scores, cx, cy, radius)

    @rx.var
    def overlay_fit_pct(self) -> str:
        """Fit percentage string for the selected candidate (e.g. '87%')."""
        if not self._overlay_agent_name:
            return ""
        for c in self._candidates:
            if c.get("name") == self._overlay_agent_name:
                pct = round(c.get("fit_score", 0.0) * 100)
                return f"{pct}%"
        return ""

    @rx.var
    def overlay_candidate(self) -> dict:
        """Full candidate dict for the overlay agent, or empty dict."""
        if not self._overlay_agent_name:
            return {}
        for c in self._candidates:
            if c.get("name") == self._overlay_agent_name:
                return c
        return {}

    # -----------------------------------------------------------------------
    # Event handlers
    # -----------------------------------------------------------------------

    async def select_task_for_assignment(self, task_id: str) -> None:
        """Load task requirements and compute ranked candidates.

        Args:
            task_id: String task ID (from UI dict).
        """
        tid = int(task_id)
        self._selected_task_id = tid
        self._overlay_agent_name = ""
        self._candidates = []

        try:
            from kaits.services import get_task_candidates

            result = await asyncio.to_thread(get_task_candidates, tid, self._db_path)
            self._selected_task_name = result.get("task_name", "")
            self._task_requirement_scores = result.get("requirement_scores", {})
            self._candidates = result.get("candidates", [])
        except Exception:
            logger.exception("AssignmentState.select_task_for_assignment failed for task %s", task_id)
            self._selected_task_id = 0

    def select_candidate(self, agent_name: str) -> None:
        """Set the overlay agent for the detailed fit view.

        Args:
            agent_name: Name of the candidate to inspect.
        """
        self._overlay_agent_name = agent_name

    def clear_assignment(self) -> None:
        """Reset all assignment state."""
        self._selected_task_id = 0
        self._selected_task_name = ""
        self._task_requirement_scores = {}
        self._candidates = []
        self._overlay_agent_name = ""

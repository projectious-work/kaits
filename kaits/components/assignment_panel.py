"""Assignment panel component — task-agent fit overlay (BACK-077).

Shows candidates ranked by fit score using the Dispatch pentagon overlay mechanic
(see dispatch-game-research.md §3.2).  The panel renders a header with the task's
requirement radar, a ranked candidate list with thumbnail radars and fit badges,
and a detailed overlay view when a candidate is selected.
"""

from __future__ import annotations

import logging

import reflex as rx

from kaits.capabilities import DIMENSIONS
from kaits.state.assignment import AssignmentState

logger = logging.getLogger(__name__)

# Radix colour scheme names for fit badge tiers (green ≥80%, yellow 50-79%, red <50%)
_FIT_COLOR_GREEN = "green"
_FIT_COLOR_YELLOW = "yellow"
_FIT_COLOR_RED = "red"


def _fit_badge_color(fit_score_str: rx.Var) -> rx.Var:
    """Map a fit score string like '0.8750' to a Radix color scheme."""
    # Convert the string to a percentage integer via a match on thresholds is not
    # feasible with Reflex Vars, so we use nested rx.cond on the raw float var.
    # fit_score comes in as a float from the dict — cast to float for comparison.
    score = fit_score_str.to(float)
    return rx.cond(
        score >= 0.8,
        _FIT_COLOR_GREEN,
        rx.cond(score >= 0.5, _FIT_COLOR_YELLOW, _FIT_COLOR_RED),
    )


def _fit_pct_str(fit_score_var: rx.Var) -> rx.Var:
    """Format a 0-1 float fit score as a percentage string for display."""
    return (fit_score_var.to(float) * 100).to(int).to(str) + "%"


def _dimension_row(dim_name: str, dim_data: rx.Var) -> rx.Component:
    """A single per-dimension breakdown row: 'Quality: 0.80 / 0.90 (89%)'."""
    agent_val = dim_data["agent"].to(float)
    task_val = dim_data["task"].to(float)
    coverage_val = dim_data["coverage"].to(float)
    return rx.flex(
        rx.text(dim_name.capitalize() + ":", size="1", weight="medium", color_scheme="gray", min_width="80px"),
        rx.text(
            (agent_val * 100).to(int).to(str) + " / " + (task_val * 100).to(int).to(str),
            size="1",
            color_scheme="gray",
        ),
        rx.badge(
            (coverage_val * 100).to(int).to(str) + "%",
            size="1",
            color_scheme=rx.cond(coverage_val >= 0.8, "green", rx.cond(coverage_val >= 0.5, "yellow", "red")),
        ),
        spacing="2",
        align="center",
        width="100%",
    )


def _candidate_row(candidate: dict) -> rx.Component:
    """A single candidate row: thumbnail radar + name/role + fit badge."""
    fit_score_val = candidate["fit_score"]
    return rx.card(
        rx.flex(
            # Thumbnail radar (60px, no grid/labels for compactness)
            rx.el.svg(
                rx.el.polygon(
                    points=candidate["thumbnail_points"],
                    fill="var(--blue-9)",
                    fill_opacity="0.35",
                    stroke="var(--blue-9)",
                    stroke_width="1.5",
                    stroke_linejoin="round",
                ),
                view_box="0 0 60 60",
                width="60px",
                height="60px",
                flex_shrink="0",
            ),
            # Name and role
            rx.flex(
                rx.text(candidate["name"], size="2", weight="medium"),
                rx.text(candidate["role"], size="1", color_scheme="gray"),
                direction="column",
                spacing="1",
                flex="1",
            ),
            # Fit badge
            rx.badge(
                _fit_pct_str(fit_score_val),
                color_scheme=_fit_badge_color(fit_score_val),
                size="2",
            ),
            spacing="3",
            align="center",
            width="100%",
        ),
        cursor="pointer",
        width="100%",
        on_click=AssignmentState.select_candidate(candidate["name"]),
        border=rx.cond(
            AssignmentState.overlay_agent_name == candidate["name"],
            "2px solid var(--accent-9)",
            "1px solid var(--gray-4)",
        ),
    )


def _overlay_detail() -> rx.Component:
    """Detailed overlay view — full-size radar overlay + per-dimension breakdown."""
    candidate = AssignmentState.overlay_candidate
    fit_score_val = candidate["fit_score"]
    per_dim = candidate["per_dimension"].to(dict[str, dict[str, float]])

    # Build the overlay radar using pre-computed polygon points from state vars.
    # We use the raw SVG approach to layer two polygons with reactive points.
    overlay_svg = rx.el.svg(
        # Background grid (four rings)
        rx.el.polygon(
            points=rx.Var.create("82.000,100.000 125.308,69.918 109.511,20.082 54.489,20.082 38.692,69.918"),
            fill="none",
            stroke="var(--gray-6)",
            stroke_width="0.75",
            stroke_dasharray="2,2",
        ),
        rx.el.polygon(
            points=rx.Var.create("64.000,100.000 118.139,62.459 97.673,3.213 30.327,3.213 9.861,62.459"),
            fill="none",
            stroke="var(--gray-6)",
            stroke_width="0.75",
        ),
        # Agent polygon (filled blue)
        rx.el.polygon(
            points=AssignmentState.overlay_agent_points,
            fill="var(--blue-9)",
            fill_opacity="0.3",
            stroke="var(--blue-9)",
            stroke_width="2",
            stroke_linejoin="round",
        ),
        # Task requirement polygon (dashed white outline)
        rx.el.polygon(
            points=AssignmentState.overlay_task_points,
            fill="none",
            fill_opacity="0",
            stroke="#ffffff",
            stroke_width="1.5",
            stroke_dasharray="4,3",
            stroke_linejoin="round",
        ),
        view_box="0 0 200 200",
        width="200px",
        height="200px",
    )

    return rx.flex(
        rx.separator(),
        # Header
        rx.flex(
            rx.text(candidate["name"], size="3", weight="bold"),
            rx.badge(
                AssignmentState.overlay_fit_pct,
                color_scheme=_fit_badge_color(fit_score_val),
                size="3",
            ),
            spacing="2",
            align="center",
        ),
        # Legend
        rx.flex(
            rx.flex(
                rx.box(width="14px", height="3px", background="var(--blue-9)", border_radius="2px"),
                rx.text("Agent", size="1", color_scheme="gray"),
                spacing="1",
                align="center",
            ),
            rx.flex(
                rx.box(
                    width="14px",
                    height="3px",
                    background="white",
                    border_radius="2px",
                    border="1px dashed white",
                ),
                rx.text("Required", size="1", color_scheme="gray"),
                spacing="1",
                align="center",
            ),
            spacing="3",
        ),
        # Overlay radar
        rx.flex(overlay_svg, justify="center", width="100%"),
        # Per-dimension breakdown
        rx.flex(
            *[
                _dimension_row(dim, per_dim[dim])
                for dim in DIMENSIONS
            ],
            direction="column",
            spacing="1",
            width="100%",
        ),
        direction="column",
        spacing="3",
        padding_top="8px",
    )


def assignment_panel() -> rx.Component:
    """Task-agent fit overlay panel — shows candidates ranked by fit score.

    Renders when a task has been selected for assignment via
    AssignmentState.select_task_for_assignment().  The panel shows:

    1. Header with task name + requirement radar chart (120px, white outline)
    2. Ranked candidate list with thumbnail radars (60px) and fit badges
    3. Detailed overlay view (200px) for the selected candidate with per-dimension breakdown
    """
    return rx.cond(
        AssignmentState.has_task_selected,
        rx.box(
            rx.flex(
                # Header
                rx.flex(
                    rx.flex(
                        rx.icon("users", size=16),
                        rx.heading("Best Fit Agents", size="3"),
                        spacing="2",
                        align="center",
                    ),
                    rx.spacer(),
                    rx.icon_button(
                        rx.icon("x", size=14),
                        variant="ghost",
                        size="1",
                        on_click=AssignmentState.clear_assignment,
                    ),
                    align="center",
                    width="100%",
                ),
                # Task name + requirement radar
                rx.flex(
                    rx.text(
                        rx.icon("clipboard-list", size=12),
                        " ",
                        AssignmentState.selected_task_name,
                        size="2",
                        color_scheme="gray",
                        weight="medium",
                    ),
                    rx.flex(
                        # White-outlined requirement pentagon (120px, no fill)
                        rx.el.svg(
                            # Background grid ring
                            rx.el.polygon(
                                points=rx.Var.create(
                                    "60.000,60.000 60.000,60.000 60.000,60.000 60.000,60.000 60.000,60.000"
                                ),
                                fill="none",
                                stroke="var(--gray-6)",
                                stroke_width="0.75",
                            ),
                            # Requirement polygon outline
                            rx.el.polygon(
                                points=AssignmentState.task_radar_points,
                                fill="none",
                                fill_opacity="0",
                                stroke="white",
                                stroke_width="2",
                                stroke_dasharray="4,3",
                                stroke_linejoin="round",
                            ),
                            view_box="0 0 120 120",
                            width="120px",
                            height="120px",
                        ),
                        justify="center",
                        width="100%",
                    ),
                    direction="column",
                    spacing="2",
                ),
                rx.separator(),
                # Candidate list
                rx.flex(
                    rx.text("Candidates", size="2", weight="medium"),
                    rx.cond(
                        AssignmentState.candidates.length() > 0,
                        rx.flex(
                            rx.foreach(AssignmentState.candidates, _candidate_row),
                            direction="column",
                            spacing="2",
                            width="100%",
                        ),
                        rx.text("No agents in roster yet.", size="2", color_scheme="gray"),
                    ),
                    direction="column",
                    spacing="2",
                ),
                # Overlay detail (shown when a candidate is selected)
                rx.cond(
                    AssignmentState.overlay_agent_name != "",
                    _overlay_detail(),
                ),
                direction="column",
                spacing="3",
                padding="16px",
            ),
            border_left="1px solid var(--gray-5)",
            min_width="300px",
            max_width="380px",
            overflow_y="auto",
            height="100%",
            background="var(--gray-1)",
        ),
    )

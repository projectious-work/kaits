"""Radar (spider) chart component for agent capability profiles — BACK-076.

Renders a five-axis pentagon chart inspired by the Dispatch game's stat
visualization (see context/research/dispatch-game-research.md §3).  Pure SVG,
no PixiJS — these charts are static per-agent visualizations.

Dimension order follows CapabilityProfile.dimensions():
    [quality, speed, reliability, breadth, efficiency]

Vertex placement starts at the top (12 o'clock) and goes clockwise, so the
visual shape matches the Dispatch pentagon layout.
"""

from __future__ import annotations

import logging
import math

import reflex as rx

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Axis labels — short form matches Dispatch abbreviation style
# ---------------------------------------------------------------------------

# Short labels for small/thumbnail sizes
_LABELS_SHORT: list[str] = ["Q", "S", "R", "B", "E"]

# Full labels for tooltips and full-size variant
_LABELS_FULL: list[str] = ["Quality", "Speed", "Reliability", "Breadth", "Efficiency"]

# Number of axes (pentagon)
_N: int = 5

# Grid rings to draw (as fractions of full radius)
_GRID_LEVELS: list[float] = [0.25, 0.5, 0.75, 1.0]


# ---------------------------------------------------------------------------
# Pure geometry helpers  (no Reflex — plain Python, testable)
# ---------------------------------------------------------------------------


def pentagon_vertex(index: int, score: float, cx: float, cy: float, radius: float) -> tuple[float, float]:
    """Compute the (x, y) coordinate of one pentagon vertex.

    Vertices start at the top (-pi/2) and advance clockwise by 2*pi/N each step.

    Args:
        index: Vertex index in [0, N-1].
        score: Score in [0.0, 1.0]; scales the radius.
        cx: Centre x of the chart.
        cy: Centre y of the chart.
        radius: Full (score=1.0) radius in pixels.

    Returns:
        (x, y) tuple as floats.
    """
    angle = -math.pi / 2 + (2 * math.pi / _N) * index  # clockwise from top
    r = score * radius
    return cx + r * math.cos(angle), cy + r * math.sin(angle)


def radar_polygon_points(
    scores: list[float],
    cx: float,
    cy: float,
    radius: float,
) -> str:
    """Convert 5 capability scores to an SVG polygon points string.

    Each score maps to a vertex on a regular pentagon, scaled by the score
    value.  Returns ``"x1,y1 x2,y2 x3,y3 x4,y4 x5,y5"`` for use in an SVG
    ``<polygon>`` element.  Vertices start at top (12 o'clock) and go
    clockwise.

    Args:
        scores: Five values in [0.0, 1.0].  If the list is shorter than 5,
            the missing scores default to 0.0.
        cx: Centre x of the chart.
        cy: Centre y of the chart.
        radius: Full (score=1.0) radius in pixels.

    Returns:
        Space-separated "x,y" pairs string.
    """
    padded = (list(scores) + [0.0] * _N)[:_N]
    parts: list[str] = []
    for i, score in enumerate(padded):
        x, y = pentagon_vertex(i, score, cx, cy, radius)
        parts.append(f"{x:.3f},{y:.3f}")
    return " ".join(parts)


def _grid_polygon_points(level: float, cx: float, cy: float, radius: float) -> str:
    """Return polygon points for a grid ring at *level* fraction of radius."""
    return radar_polygon_points([level] * _N, cx, cy, radius)


def _label_position(index: int, cx: float, cy: float, radius: float, margin: float = 10.0) -> tuple[float, float]:
    """Return (x, y) for the axis label at *index*, placed just beyond the full radius."""
    angle = -math.pi / 2 + (2 * math.pi / _N) * index
    r = radius + margin
    return cx + r * math.cos(angle), cy + r * math.sin(angle)


def _text_anchor(index: int) -> str:
    """SVG text-anchor for a label at *index*, based on horizontal position.

    Uses the cosine of the vertex angle to determine left/right/centre alignment.
    A small epsilon (0.1) is used so the top vertex (cos ≈ 0) gets 'middle'.
    """
    angle = -math.pi / 2 + (2 * math.pi / _N) * index
    cos_val = math.cos(angle)
    # cos > 0.1 → right side of pentagon → start-align
    # cos < -0.1 → left side of pentagon → end-align
    # otherwise (near top/bottom) → middle
    if cos_val > 0.1:
        return "start"
    if cos_val < -0.1:
        return "end"
    return "middle"


# ---------------------------------------------------------------------------
# SVG building blocks
# ---------------------------------------------------------------------------


def _bg_grid(cx: float, cy: float, radius: float) -> list[rx.Component]:
    """Return background grid polygon elements (four concentric pentagons)."""
    elements: list[rx.Component] = []
    for level in _GRID_LEVELS:
        elements.append(
            rx.el.polygon(
                points=_grid_polygon_points(level, cx, cy, radius),
                fill="none",
                stroke="var(--gray-6)",
                stroke_width="0.75",
                stroke_dasharray="2,2" if level < 1.0 else "none",
            )
        )
    return elements


def _axis_lines(cx: float, cy: float, radius: float) -> list[rx.Component]:
    """Return axis lines from centre to each full-radius vertex."""
    elements: list[rx.Component] = []
    for i in range(_N):
        x, y = pentagon_vertex(i, 1.0, cx, cy, radius)
        elements.append(
            rx.el.line(
                x1=str(cx),
                y1=str(cy),
                x2=f"{x:.3f}",
                y2=f"{y:.3f}",
                stroke="var(--gray-7)",
                stroke_width="0.75",
            )
        )
    return elements


def _axis_labels(cx: float, cy: float, radius: float, short: bool = True) -> list[rx.Component]:
    """Return axis label text elements.

    Args:
        cx: Centre x.
        cy: Centre y.
        radius: Full radius.
        short: If True, use single-letter labels; otherwise full names.
    """
    labels = _LABELS_SHORT if short else _LABELS_FULL
    margin = 10.0 if short else 14.0
    font_size = "9" if short else "10"
    elements: list[rx.Component] = []
    for i, label in enumerate(labels):
        lx, ly = _label_position(i, cx, cy, radius, margin=margin)
        elements.append(
            rx.el.text(
                label,
                x=f"{lx:.3f}",
                y=f"{ly:.3f}",
                text_anchor=_text_anchor(i),
                dominant_baseline="middle",
                font_size=font_size,
                font_family="var(--font-sans, sans-serif)",
                fill="var(--gray-11)",
                font_weight="500",
            )
        )
    return elements


def _data_polygon(
    points_str: str,
    fill_color: str,
    fill_opacity: str,
    stroke_color: str,
    stroke_width: str = "2",
    stroke_dasharray: str | None = None,
) -> rx.Component:
    """Render a single data polygon."""
    extra: dict[str, str] = {}
    if stroke_dasharray:
        extra["stroke_dasharray"] = stroke_dasharray
    return rx.el.polygon(
        points=points_str,
        fill=fill_color,
        fill_opacity=fill_opacity,
        stroke=stroke_color,
        stroke_width=stroke_width,
        stroke_opacity="0.9",
        stroke_linejoin="round",
        **extra,
    )


# ---------------------------------------------------------------------------
# Public component API
# ---------------------------------------------------------------------------


def radar_chart(
    scores: list[float],
    size: int = 120,
    color: str = "var(--blue-9)",
    show_labels: bool = True,
    show_grid: bool = True,
) -> rx.Component:
    """Render a single-profile radar chart.

    Args:
        scores: Five capability values in [0.0, 1.0].
        size: Width and height of the SVG in pixels.  Use 60 for thumbnail,
            120 for small (default), 200 for full.
        color: CSS colour for the agent polygon fill and stroke.
        show_labels: Whether to draw axis labels.
        show_grid: Whether to draw background grid rings.

    Returns:
        An ``rx.el.svg`` component.
    """
    cx = size / 2
    cy = size / 2
    # Leave margin for labels
    label_margin = 18 if show_labels else 4
    radius = cx - label_margin

    children: list[rx.Component] = []

    if show_grid:
        children.extend(_bg_grid(cx, cy, radius))
        children.extend(_axis_lines(cx, cy, radius))

    # Data polygon
    points_str = radar_polygon_points(scores, cx, cy, radius)
    children.append(
        _data_polygon(
            points_str,
            fill_color=color,
            fill_opacity="0.3",
            stroke_color=color,
        )
    )

    if show_labels:
        short = size < 160
        children.extend(_axis_labels(cx, cy, radius, short=short))

    return rx.el.svg(
        *children,
        view_box=f"0 0 {size} {size}",
        width=f"{size}px",
        height=f"{size}px",
    )


def radar_chart_thumbnail(
    scores: list[float],
    size: int = 60,
    color: str = "var(--blue-9)",
) -> rx.Component:
    """Minimal thumbnail variant — just the filled polygon, no grid or labels.

    Suitable for agent card grids where space is constrained and the shape
    itself is the information.

    Args:
        scores: Five capability values in [0.0, 1.0].
        size: Width and height in pixels (default 60).
        color: CSS colour for fill and stroke.

    Returns:
        An ``rx.el.svg`` component.
    """
    cx = size / 2
    cy = size / 2
    radius = cx - 4  # minimal margin

    points_str = radar_polygon_points(scores, cx, cy, radius)
    return rx.el.svg(
        _data_polygon(
            points_str,
            fill_color=color,
            fill_opacity="0.35",
            stroke_color=color,
            stroke_width="1.5",
        ),
        view_box=f"0 0 {size} {size}",
        width=f"{size}px",
        height=f"{size}px",
    )


def radar_chart_overlay(
    agent_scores: list[float],
    task_scores: list[float],
    size: int = 120,
    agent_color: str = "var(--blue-9)",
    fit_pct: int | None = None,
) -> rx.Component:
    """Overlay mode: agent capabilities vs task requirements.

    Renders two polygons:
    - Agent: filled, semi-transparent in *agent_color*.
    - Task requirement: white dashed outline, no fill — gaps show uncovered requirements.
    - Optional fit percentage displayed in the centre.

    Args:
        agent_scores: Five agent capability values in [0.0, 1.0].
        task_scores: Five task requirement values in [0.0, 1.0].
        size: Width and height of the SVG in pixels.
        agent_color: CSS colour for the agent polygon.
        fit_pct: Pre-computed fit percentage (0-100) to display in centre.
            If None, no centre label is shown.

    Returns:
        An ``rx.el.svg`` component.
    """
    cx = size / 2
    cy = size / 2
    label_margin = 18
    radius = cx - label_margin

    children: list[rx.Component] = []

    # Background grid
    children.extend(_bg_grid(cx, cy, radius))
    children.extend(_axis_lines(cx, cy, radius))

    # Agent polygon (filled)
    agent_pts = radar_polygon_points(agent_scores, cx, cy, radius)
    children.append(
        _data_polygon(
            agent_pts,
            fill_color=agent_color,
            fill_opacity="0.3",
            stroke_color=agent_color,
        )
    )

    # Task requirement polygon (dashed white outline, no fill)
    task_pts = radar_polygon_points(task_scores, cx, cy, radius)
    children.append(
        _data_polygon(
            task_pts,
            fill_color="none",
            fill_opacity="0",
            stroke_color="#ffffff",
            stroke_width="1.5",
            stroke_dasharray="4,3",
        )
    )

    # Axis labels
    children.extend(_axis_labels(cx, cy, radius, short=True))

    # Centre fit percentage
    if fit_pct is not None:
        children.append(
            rx.el.text(
                f"{fit_pct}%",
                x=str(cx),
                y=str(cy),
                text_anchor="middle",
                dominant_baseline="middle",
                font_size="11",
                font_family="var(--font-sans, sans-serif)",
                font_weight="700",
                fill="var(--gray-12)",
            )
        )

    return rx.el.svg(
        *children,
        view_box=f"0 0 {size} {size}",
        width=f"{size}px",
        height=f"{size}px",
    )

"""Tests for kaits/components/radar_chart.py — BACK-076."""

from __future__ import annotations

import math

from kaits.components.radar_chart import (
    _N,
    _grid_polygon_points,
    _label_position,
    _text_anchor,
    pentagon_vertex,
    radar_chart,
    radar_chart_overlay,
    radar_chart_thumbnail,
    radar_polygon_points,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_UNIFORM_HALF = [0.5] * 5
_ALL_ZEROS = [0.0] * 5
_ALL_ONES = [1.0] * 5
_MIXED = [1.0, 0.5, 0.0, 0.75, 0.25]

_CX = 50.0
_CY = 50.0
_R = 40.0


def _parse_points(points_str: str) -> list[tuple[float, float]]:
    """Parse 'x1,y1 x2,y2 ...' into a list of (x, y) tuples."""
    pairs = []
    for token in points_str.strip().split():
        x_str, y_str = token.split(",")
        pairs.append((float(x_str), float(y_str)))
    return pairs


# ---------------------------------------------------------------------------
# pentagon_vertex
# ---------------------------------------------------------------------------


def test_vertex_count_is_always_five():
    """radar_polygon_points always returns 5 vertices."""
    pts = _parse_points(radar_polygon_points(_ALL_ONES, _CX, _CY, _R))
    assert len(pts) == 5


def test_vertex_zero_score_at_centre():
    """A score of 0.0 maps to the centre point."""
    x, y = pentagon_vertex(0, 0.0, _CX, _CY, _R)
    assert abs(x - _CX) < 1e-9
    assert abs(y - _CY) < 1e-9


def test_vertex_full_score_at_radius():
    """A score of 1.0 places the vertex exactly at full radius from centre."""
    for i in range(_N):
        x, y = pentagon_vertex(i, 1.0, _CX, _CY, _R)
        dist = math.sqrt((x - _CX) ** 2 + (y - _CY) ** 2)
        assert abs(dist - _R) < 1e-6, f"vertex {i}: dist={dist} != radius={_R}"


def test_vertex_top_is_above_centre():
    """Vertex 0 (top, 12 o'clock) has y < cy for score > 0."""
    x, y = pentagon_vertex(0, 1.0, _CX, _CY, _R)
    assert y < _CY, f"Top vertex should be above centre, got y={y}"
    assert abs(x - _CX) < 1e-6, f"Top vertex should be vertically centred, got x={x}"


def test_vertex_score_proportional_to_radius():
    """Vertex distance scales linearly with score."""
    for score in [0.25, 0.5, 0.75, 1.0]:
        x, y = pentagon_vertex(2, score, _CX, _CY, _R)
        dist = math.sqrt((x - _CX) ** 2 + (y - _CY) ** 2)
        assert abs(dist - score * _R) < 1e-6


# ---------------------------------------------------------------------------
# radar_polygon_points
# ---------------------------------------------------------------------------


def test_all_zeros_returns_five_centre_points():
    """All-zero scores produce five points at the centre."""
    pts = _parse_points(radar_polygon_points(_ALL_ZEROS, _CX, _CY, _R))
    for x, y in pts:
        assert abs(x - _CX) < 1e-9
        assert abs(y - _CY) < 1e-9


def test_all_ones_produces_regular_pentagon():
    """All-ones scores produce a regular pentagon (all vertices equidistant from centre).

    Tolerance is 1e-3 because the polygon points string uses 3 decimal places,
    so parsing back introduces up to ~0.5e-3 rounding error per coordinate.
    """
    pts = _parse_points(radar_polygon_points(_ALL_ONES, _CX, _CY, _R))
    dists = [math.sqrt((x - _CX) ** 2 + (y - _CY) ** 2) for x, y in pts]
    for d in dists:
        assert abs(d - _R) < 1e-3


def test_uniform_half_scores_produce_half_radius():
    """Uniform 0.5 scores produce vertices at roughly half the radius.

    Tolerance is 1e-3 due to the 3dp string serialisation round-trip.
    """
    pts = _parse_points(radar_polygon_points(_UNIFORM_HALF, _CX, _CY, _R))
    for x, y in pts:
        dist = math.sqrt((x - _CX) ** 2 + (y - _CY) ** 2)
        assert abs(dist - 0.5 * _R) < 1e-3


def test_mixed_scores_respect_individual_scaling():
    """Each vertex in a mixed score list scales independently.

    Tolerance is 1e-3 due to the 3dp string serialisation round-trip.
    """
    pts = _parse_points(radar_polygon_points(_MIXED, _CX, _CY, _R))
    expected_dists = [s * _R for s in _MIXED]
    for i, (x, y) in enumerate(pts):
        dist = math.sqrt((x - _CX) ** 2 + (y - _CY) ** 2)
        assert abs(dist - expected_dists[i]) < 1e-3, f"vertex {i}: got {dist}, expected {expected_dists[i]}"


def test_short_score_list_padded_with_zeros():
    """Lists shorter than 5 are zero-padded to always return 5 vertices."""
    pts = _parse_points(radar_polygon_points([1.0, 1.0], _CX, _CY, _R))
    assert len(pts) == 5
    # First two should be at full radius; remaining three at centre
    dist0 = math.sqrt((pts[0][0] - _CX) ** 2 + (pts[0][1] - _CY) ** 2)
    assert abs(dist0 - _R) < 1e-6
    for x, y in pts[2:]:
        dist = math.sqrt((x - _CX) ** 2 + (y - _CY) ** 2)
        assert dist < 1e-6


def test_points_string_format():
    """Output is a space-separated 'x,y' string with 5 pairs."""
    pts_str = radar_polygon_points(_ALL_ONES, _CX, _CY, _R)
    tokens = pts_str.split(" ")
    assert len(tokens) == 5
    for t in tokens:
        assert "," in t
        x_s, y_s = t.split(",")
        float(x_s)  # must be parseable
        float(y_s)


# ---------------------------------------------------------------------------
# _grid_polygon_points
# ---------------------------------------------------------------------------


def test_grid_polygon_at_full_level_matches_full_radius():
    """Grid ring at level=1.0 produces the same points as all-ones data polygon."""
    grid_pts = _parse_points(_grid_polygon_points(1.0, _CX, _CY, _R))
    data_pts = _parse_points(radar_polygon_points(_ALL_ONES, _CX, _CY, _R))
    for (gx, gy), (dx, dy) in zip(grid_pts, data_pts, strict=False):
        assert abs(gx - dx) < 1e-3
        assert abs(gy - dy) < 1e-3


def test_grid_polygon_levels_are_proportional():
    """Grid rings at 0.25, 0.5, 0.75, 1.0 are proportionally spaced.

    Tolerance is 1e-3 due to the 3dp string serialisation round-trip.
    """
    for level in [0.25, 0.5, 0.75, 1.0]:
        pts = _parse_points(_grid_polygon_points(level, _CX, _CY, _R))
        for x, y in pts:
            dist = math.sqrt((x - _CX) ** 2 + (y - _CY) ** 2)
            assert abs(dist - level * _R) < 1e-3


# ---------------------------------------------------------------------------
# _text_anchor
# ---------------------------------------------------------------------------


def test_top_vertex_has_middle_anchor():
    """Vertex 0 (top) should have text-anchor='middle'."""
    assert _text_anchor(0) == "middle"


def test_right_vertices_have_start_anchor():
    """Vertices on the right side should have text-anchor='start'."""
    # Vertex 1 and 2 are on the right side for a standard pentagon
    assert _text_anchor(1) == "start"
    assert _text_anchor(2) == "start"


def test_left_vertices_have_end_anchor():
    """Vertices on the left side should have text-anchor='end'."""
    assert _text_anchor(3) == "end"
    assert _text_anchor(4) == "end"


# ---------------------------------------------------------------------------
# _label_position
# ---------------------------------------------------------------------------


def test_label_position_beyond_radius():
    """Labels should be placed beyond the full radius."""
    for i in range(_N):
        lx, ly = _label_position(i, _CX, _CY, _R, margin=10.0)
        dist = math.sqrt((lx - _CX) ** 2 + (ly - _CY) ** 2)
        assert dist > _R, f"Label {i} at dist={dist} not beyond radius={_R}"


# ---------------------------------------------------------------------------
# SVG component smoke tests
# ---------------------------------------------------------------------------


def test_radar_chart_returns_component():
    """radar_chart() returns a Reflex component without error."""
    import reflex as rx

    comp = radar_chart(_ALL_ONES, size=120, color="var(--blue-9)")
    assert isinstance(comp, rx.Component)


def test_radar_chart_thumbnail_returns_component():
    """radar_chart_thumbnail() returns a Reflex component without error."""
    import reflex as rx

    comp = radar_chart_thumbnail(_UNIFORM_HALF, size=60)
    assert isinstance(comp, rx.Component)


def test_radar_chart_overlay_returns_component():
    """radar_chart_overlay() returns a Reflex component without error."""
    import reflex as rx

    comp = radar_chart_overlay(_UNIFORM_HALF, _MIXED, size=120, fit_pct=75)
    assert isinstance(comp, rx.Component)


def test_radar_chart_overlay_without_fit_pct():
    """radar_chart_overlay() works when fit_pct is omitted."""
    import reflex as rx

    comp = radar_chart_overlay(_ALL_ONES, _ALL_ZEROS, size=120)
    assert isinstance(comp, rx.Component)


def test_radar_chart_no_labels():
    """radar_chart() with show_labels=False still returns a valid component."""
    import reflex as rx

    comp = radar_chart(_MIXED, size=60, show_labels=False, show_grid=False)
    assert isinstance(comp, rx.Component)

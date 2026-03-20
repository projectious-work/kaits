"""Dashboard state — KPI aggregation, activity feed, view toggle, floor plan (BACK-060)."""

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta

import reflex as rx

from kaits.agents import AgentDefinition
from kaits.availability import AVAILABLE, BUSY, RESTING, RETURNING, get_cooldown_pct
from kaits.config import settings
from kaits.db import init_db, load_all_agents_from_db, load_all_tasks
from kaits.event_log import (
    EVENT_HANDOFF_CREATED,
    EVENT_HEARTBEAT_OK,
    EVENT_HEARTBEAT_TICK,
    EVENT_TASK_COMPLETED,
    EVENT_TASK_CREATED,
    EVENT_TASK_FAILED,
    EVENT_TASK_STARTED,
    EVENT_TASK_UPDATED,
    EVENT_TRIGGER_COMPLETED,
    EVENT_TRIGGER_FAILED,
    EVENT_TRIGGER_FIRED,
    Event,
    load_recent_events,
)
from kaits.tasks import TaskDefinition

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Event type → color mapping for activity feed
# ---------------------------------------------------------------------------

_EVENT_COLORS: dict[str, str] = {
    EVENT_TASK_COMPLETED: "green",
    EVENT_TASK_STARTED: "blue",
    EVENT_TASK_CREATED: "blue",
    EVENT_TASK_UPDATED: "blue",
    EVENT_TASK_FAILED: "red",
    EVENT_HEARTBEAT_TICK: "gray",
    EVENT_HEARTBEAT_OK: "gray",
    EVENT_HANDOFF_CREATED: "purple",
    "trigger_fired": "orange",
    "human_review_requested": "orange",
}

# ---------------------------------------------------------------------------
# Floor plan room definitions
# ---------------------------------------------------------------------------

_ROOMS: dict[str, dict[str, int]] = {
    "dev_office": {"x": 60, "y": 60, "w": 220, "h": 160},
    "qa_lab": {"x": 300, "y": 60, "w": 180, "h": 160},
    "pm_room": {"x": 500, "y": 60, "w": 180, "h": 160},
    "meeting": {"x": 60, "y": 240, "w": 280, "h": 120},
    "library": {"x": 360, "y": 240, "w": 180, "h": 120},
    "server": {"x": 560, "y": 240, "w": 120, "h": 120},
    "break_room": {"x": 60, "y": 380, "w": 280, "h": 100},
    "manager": {"x": 360, "y": 380, "w": 160, "h": 100},
}

_ROOM_LABELS: dict[str, str] = {
    "dev_office": "DEV OFFICE",
    "qa_lab": "QA LAB",
    "pm_room": "PM WAR ROOM",
    "meeting": "MEETING ROOM",
    "library": "RESEARCH LIBRARY",
    "server": "SERVER ROOM",
    "break_room": "BREAK ROOM",
    "manager": "MANAGER'S OFFICE",
}

# Ordered list — more specific keywords first to avoid false matches
# (e.g., "QA Engineer" must match "qa" before "engineer")
_ROLE_KEYWORDS_TO_ROOM: list[tuple[str, str]] = [
    ("qa", "qa_lab"),
    ("test", "qa_lab"),
    ("quality", "qa_lab"),
    ("watchdog", "server"),
    ("research", "library"),
    ("data", "library"),
    ("pm", "pm_room"),
    ("product", "pm_room"),
    ("manager", "pm_room"),
    ("analyst", "pm_room"),
    ("engineer", "dev_office"),
    ("developer", "dev_office"),
    ("devops", "dev_office"),
    ("software", "dev_office"),
    ("assistant", "break_room"),
]

_STATUS_COLORS: dict[str, str] = {
    "executing": "#2f9e44",
    "assigned": "#1971c2",
    "ready": "#1971c2",
    "in_review": "#6741d9",
    "draft": "#495057",
    "idle": "#495057",
    "paused": "#e8590c",
    "failed": "#e03131",
    "completed": "#2f9e44",
}

# Availability state → dot color (BACK-078)
_AVAILABILITY_COLORS: dict[str, str] = {
    AVAILABLE: "#495057",   # dim gray — idle
    BUSY: "#2f9e44",        # green — active
    RETURNING: "#e8590c",   # amber — transitioning
    RESTING: "#495057",     # dim gray (darker via low alpha in PixiJS)
}


def _agent_room(agent: AgentDefinition) -> str:
    """Determine which room an agent belongs in.

    Uses department first (if set), then falls back to role keyword matching.
    """
    dept = agent.department.lower().strip()
    if dept:
        # Direct room key match (e.g., department="qa_lab")
        if dept in _ROOMS:
            return dept
        # Keyword match on department string
        for keyword, room in _ROLE_KEYWORDS_TO_ROOM:
            if keyword in dept:
                return room
    # Fall back to role keywords
    role_lower = agent.role.lower()
    for keyword, room in _ROLE_KEYWORDS_TO_ROOM:
        if keyword in role_lower:
            return room
    return "break_room"


def _agent_initials(name: str) -> str:
    """Get 2-letter initials from agent name."""
    parts = name.replace("-", " ").split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return name[:2].upper()


class DashboardState(rx.State):
    """Aggregated dashboard state — KPIs, pipeline, activity feed, floor plan."""

    # Private raw data
    _agents: dict[str, AgentDefinition] = {}
    _tasks: list[TaskDefinition] = []
    _recent_events: list[Event] = []

    # UI state
    view_mode: str = "task_flow"

    # DB path (overridable in tests)
    _db_path: str = settings.db_path

    # --- Lifecycle ---

    async def on_load(self) -> None:
        """Load all dashboard data from DB."""
        await asyncio.to_thread(init_db, self._db_path)
        # Load company profile (BACK-056)
        from kaits.company import load_company_profile

        load_company_profile()
        self._agents = await asyncio.to_thread(load_all_agents_from_db, self._db_path)
        self._tasks = await asyncio.to_thread(load_all_tasks, self._db_path)
        self._recent_events = await asyncio.to_thread(load_recent_events, 50, self._db_path)

    def set_view_mode(self, mode: str) -> None:
        """Toggle between task_flow and office_view."""
        self.view_mode = mode

    # --- KPI computed vars ---

    @rx.var
    def kpi_agent_count(self) -> str:
        return str(len(self._agents))

    @rx.var
    def kpi_active_tasks(self) -> str:
        count = sum(1 for t in self._tasks if t.status in ("assigned", "executing", "in_review"))
        return str(count)

    @rx.var
    def kpi_done_today(self) -> str:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        count = sum(
            1 for e in self._recent_events if e.event_type == EVENT_TASK_COMPLETED and e.timestamp.startswith(today)
        )
        return str(count)

    @rx.var
    def kpi_needs_review(self) -> str:
        count = sum(
            1
            for t in self._tasks
            if t.requires_human_review and t.status in ("ready", "assigned", "in_review", "executing")
        )
        return str(count)

    @rx.var
    def kpi_health(self) -> str:
        total = len(self._tasks)
        if total == 0:
            return "good"
        failed = sum(1 for t in self._tasks if t.status == "failed")
        ratio = failed / total
        if ratio < 0.1:
            return "good"
        if ratio < 0.3:
            return "warn"
        return "critical"

    @rx.var
    def kpi_health_label(self) -> str:
        h = self.kpi_health
        if h == "good":
            return "OK"
        if h == "warn":
            return "WARN"
        return "CRIT"

    @rx.var
    def kpi_health_color(self) -> str:
        h = self.kpi_health
        if h == "good":
            return "green"
        if h == "warn":
            return "orange"
        return "red"

    # --- Sparkline data (7-day trends for KPI cards) ---

    @rx.var
    def kpi_sparklines(self) -> dict[str, str]:
        """7-day SVG polyline points for KPI sparklines.

        Returns a dict with keys matching KPI names, values are SVG polyline
        points strings (e.g., "0,20 10,15 20,18 ...") scaled to fit a 60x20 viewport.
        """
        now = datetime.now(UTC)
        # Count completed tasks per day (last 7 days)
        daily_completed: list[int] = []
        daily_events: list[int] = []
        for day_offset in range(6, -1, -1):
            day = (now - timedelta(days=day_offset)).strftime("%Y-%m-%d")
            completed = sum(
                1 for e in self._recent_events if e.event_type == EVENT_TASK_COMPLETED and e.timestamp.startswith(day)
            )
            daily_completed.append(completed)
            total = sum(1 for e in self._recent_events if e.timestamp.startswith(day))
            daily_events.append(total)

        def _to_points(values: list[int], width: int = 60, height: int = 18) -> str:
            if not values or max(values) == 0:
                # Flat line at bottom
                return " ".join(f"{i * (width // max(len(values) - 1, 1))},{height}" for i in range(len(values)))
            max_val = max(values)
            step_x = width // max(len(values) - 1, 1)
            return " ".join(f"{i * step_x},{height - int(v / max_val * height)}" for i, v in enumerate(values))

        return {
            "done": _to_points(daily_completed),
            "events": _to_points(daily_events),
        }

    # --- Pipeline computed vars (one per column) ---

    def _tasks_by_statuses(self, statuses: set[str], limit: int = 8) -> list[dict[str, str]]:
        """Filter tasks by status set and convert to UI dicts."""
        result = []
        for t in self._tasks:
            if t.status in statuses:
                result.append(
                    {
                        "id": str(t.id or 0),
                        "title": t.title,
                        "priority": t.priority,
                        "target": t.target or "unassigned",
                        "status": t.status,
                        "requires_review": str(t.requires_human_review),
                    }
                )
                if len(result) >= limit:
                    break
        return result

    @rx.var
    def pipeline_draft(self) -> list[dict[str, str]]:
        return self._tasks_by_statuses({"draft"})

    @rx.var
    def pipeline_active(self) -> list[dict[str, str]]:
        return self._tasks_by_statuses({"ready", "assigned"})

    @rx.var
    def pipeline_executing(self) -> list[dict[str, str]]:
        return self._tasks_by_statuses({"executing"})

    @rx.var
    def pipeline_review(self) -> list[dict[str, str]]:
        return self._tasks_by_statuses({"in_review", "paused"})

    @rx.var
    def pipeline_done(self) -> list[dict[str, str]]:
        return self._tasks_by_statuses({"completed"})

    @rx.var
    def pipeline_counts(self) -> dict[str, str]:
        counts: dict[str, int] = {
            "draft": 0,
            "active": 0,
            "executing": 0,
            "review": 0,
            "done": 0,
        }
        for t in self._tasks:
            if t.status == "draft":
                counts["draft"] += 1
            elif t.status in ("ready", "assigned"):
                counts["active"] += 1
            elif t.status == "executing":
                counts["executing"] += 1
            elif t.status in ("in_review", "paused"):
                counts["review"] += 1
            elif t.status == "completed":
                counts["done"] += 1
        return {k: str(v) for k, v in counts.items()}

    # --- Activity feed ---

    @rx.var
    def activity_feed(self) -> list[dict[str, str]]:
        """Most recent events as UI dicts with color coding."""
        feed = []
        for e in self._recent_events[-20:]:
            # Skip heartbeat OK events (noise)
            if e.event_type == EVENT_HEARTBEAT_OK:
                continue
            summary = e.payload.get("summary", e.payload.get("title", e.event_type))
            feed.append(
                {
                    "timestamp": e.timestamp[11:19] if len(e.timestamp) > 19 else e.timestamp,
                    "event_type": e.event_type.replace("_", " "),
                    "source": e.source or e.agent_id or "system",
                    "summary": str(summary),
                    "color": _EVENT_COLORS.get(e.event_type, "gray"),
                }
            )
        return list(reversed(feed))  # newest first

    # --- Floor plan agent positions ---

    @rx.var
    def agent_floor_positions(self) -> list[dict[str, str]]:
        """Map each agent to a room with x/y coordinates for floor plan rendering.

        Uses the ``availability`` field from the agent record (BACK-078) instead
        of deriving status from the task table.  Includes ``cooldown_pct`` for
        PixiJS arc rendering.
        """
        # Group agents by room
        room_agents: dict[str, list[AgentDefinition]] = {}
        for agent in self._agents.values():
            room = _agent_room(agent)
            room_agents.setdefault(room, []).append(agent)

        positions = []
        for room_id, agents in room_agents.items():
            room = _ROOMS.get(room_id, _ROOMS["break_room"])
            for i, agent in enumerate(agents):
                # Position agents in a grid within the room
                col = i % 3
                row_idx = i // 3
                x = room["x"] + 40 + col * 55
                y = room["y"] + 50 + row_idx * 45

                availability = agent.availability or AVAILABLE
                color = _AVAILABILITY_COLORS.get(availability, "#495057")

                # Cooldown percentage for PixiJS arc (returning/resting only)
                cooldown_pct = get_cooldown_pct(agent.name, self._db_path)

                positions.append(
                    {
                        "name": agent.name,
                        "initials": _agent_initials(agent.name),
                        "room": room_id,
                        "room_label": _ROOM_LABELS.get(room_id, room_id),
                        "x": str(x),
                        "y": str(y),
                        # Keep "status" key for backward compatibility with PixiJS ticker
                        "status": "idle" if availability == AVAILABLE else "active",
                        "availability": availability,
                        "color": color,
                        "cooldown_pct": str(cooldown_pct),
                        "level": agent.level,
                        "role": agent.role,
                    }
                )
        return positions

    # --- Active triggers ---

    @rx.var
    def active_triggers_list(self) -> list[dict[str, str]]:
        """Recent trigger events for the right sidebar."""
        triggers = []
        for e in reversed(self._recent_events):
            if e.event_type == "trigger_fired":
                triggers.append(
                    {
                        "name": e.payload.get("trigger", "unknown"),
                        "fired_at": e.timestamp[11:19] if len(e.timestamp) > 19 else e.timestamp,
                        "agent": e.source or e.agent_id or "system",
                        "status": e.payload.get("status", "running"),
                    }
                )
                if len(triggers) >= 5:
                    break
        return triggers

    # --- Trigger run history (BACK-065) ---

    @rx.var
    def trigger_run_history(self) -> list[dict[str, str]]:
        """Last 5 trigger runs (fired/completed/failed) with status and timing."""
        runs: list[dict[str, str]] = []
        for e in reversed(self._recent_events):
            if e.event_type in (EVENT_TRIGGER_FIRED, EVENT_TRIGGER_COMPLETED, EVENT_TRIGGER_FAILED):
                status = "running"
                if e.event_type == EVENT_TRIGGER_COMPLETED:
                    status = "pass"
                elif e.event_type == EVENT_TRIGGER_FAILED:
                    status = "fail"
                runs.append(
                    {
                        "name": e.payload.get("trigger", e.payload.get("name", "unknown")),
                        "status": status,
                        "timestamp": e.timestamp[11:19] if len(e.timestamp) > 19 else e.timestamp,
                        "date": e.timestamp[:10] if len(e.timestamp) >= 10 else "",
                        "agent": e.source or e.agent_id or "system",
                    }
                )
                if len(runs) >= 5:
                    break
        return runs

    # --- Heartbeat ticks (for sparkline-like display) ---

    @rx.var
    def heartbeat_ticks(self) -> list[dict[str, str]]:
        """Last 10 heartbeat events as active/inactive dots."""
        ticks = []
        for e in self._recent_events:
            if e.event_type == EVENT_HEARTBEAT_TICK:
                ticks.append({"active": "true"})
            elif e.event_type == EVENT_HEARTBEAT_OK:
                ticks.append({"active": "false"})
        # Take last 10
        return ticks[-10:] if len(ticks) > 10 else ticks

    @rx.var
    def total_events_today(self) -> str:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        count = sum(1 for e in self._recent_events if e.timestamp.startswith(today))
        return str(count)

    @rx.var
    def queue_depth(self) -> str:
        count = sum(1 for t in self._tasks if t.status in ("draft", "ready"))
        return str(count)

    # --- Room definitions for SVG ---

    @rx.var
    def floor_rooms(self) -> list[dict[str, str]]:
        """Room rectangles for SVG rendering."""
        rooms = []
        for room_id, coords in _ROOMS.items():
            rooms.append(
                {
                    "id": room_id,
                    "label": _ROOM_LABELS.get(room_id, room_id),
                    "x": str(coords["x"]),
                    "y": str(coords["y"]),
                    "w": str(coords["w"]),
                    "h": str(coords["h"]),
                }
            )
        return rooms

    @rx.var
    def floor_rooms_json(self) -> str:
        """Room data as JSON string for PixiJS consumption."""
        return json.dumps(self.floor_rooms)

    @rx.var
    def agent_floor_positions_json(self) -> str:
        """Agent position data as JSON string for PixiJS consumption."""
        return json.dumps(self.agent_floor_positions)

    # --- Capability radar chart data (BACK-076) ---

    @rx.var
    def agent_capabilities(self) -> list[dict[str, str]]:
        """Agent names with pre-computed radar polygon points for capability charts.

        Returns a list of dicts with:
            name    — agent name
            role    — agent role
            level   — agent level string
            points  — SVG polygon points string for a 120px radar chart (radius=42)
            quality, speed, reliability, breadth, efficiency — score strings (0.0-1.0)

        Scores are read from the stored ``capability_scores`` JSON on the agent record.
        Agents with no stored scores show neutral 0.5 defaults.
        """
        from kaits.capabilities import CapabilityProfile
        from kaits.components.radar_chart import radar_polygon_points

        result: list[dict[str, str]] = []
        for agent in self._agents.values():
            cap = CapabilityProfile.from_dict(agent.capability_scores or {})
            # 120px chart: cx=cy=60, label_margin=18 → radius=42
            pts = radar_polygon_points(cap.values(), cx=60.0, cy=60.0, radius=42.0)
            result.append(
                {
                    "name": agent.name,
                    "role": agent.role,
                    "level": agent.level,
                    "points": pts,
                    "quality": f"{cap.quality:.2f}",
                    "speed": f"{cap.speed:.2f}",
                    "reliability": f"{cap.reliability:.2f}",
                    "breadth": f"{cap.breadth:.2f}",
                    "efficiency": f"{cap.efficiency:.2f}",
                }
            )
        return result

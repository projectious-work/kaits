"""Heartbeat scheduler — cron-driven agent tick for autonomous execution (BACK-046, DEC-026).

The heartbeat scheduler wakes automation agents on a configurable interval.
Each tick, the agent evaluates its assigned tasks and decides whether action
is needed. If nothing requires attention, the tick is silent (HEARTBEAT_OK).

Design references:
- OpenClaw: cron-triggered heartbeat with HEARTBEAT_OK suppression (RESEARCH §13.1)
- DEC-026: tick interval as autonomy knob, cost caps per tick
- DEC-025: provider-agnostic — uses kaits provider abstraction
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from kaits.event_log import (
    EVENT_HEARTBEAT_OK,
    EVENT_HEARTBEAT_TICK,
    append_event,
)
from kaits.standing_tasks import StandingTaskRegistry, execute_standing_tasks

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Default heartbeat intervals by autonomy level (seconds).
DEFAULT_INTERVALS: dict[str, int] = {
    "supervised": 3600,  # 60 min — low autonomy, low cost
    "guided": 1800,  # 30 min — standard
    "autonomous": 600,  # 10 min — high autonomy, proactive
}

# Maximum heartbeat TTL (auto-expire after this duration in seconds).
DEFAULT_MAX_TTL_SECONDS = 72 * 3600  # 72 hours (like Claude Code /loop)


@dataclass
class HeartbeatConfig:
    """Per-agent heartbeat configuration."""

    agent_name: str
    interval_seconds: int = 1800  # default 30 min
    max_ttl_seconds: int = DEFAULT_MAX_TTL_SECONDS
    cost_cap_per_tick: float = 0.05  # max $ per tick
    active_hours: tuple[int, int] | None = None  # (start_hour, end_hour) UTC, None = always
    enabled: bool = True


@dataclass
class HeartbeatState:
    """Runtime state for a single agent's heartbeat."""

    config: HeartbeatConfig
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_tick_at: datetime | None = None
    tick_count: int = 0
    ok_count: int = 0  # ticks where no action was needed
    total_cost: float = 0.0
    _running: bool = False


# ---------------------------------------------------------------------------
# Heartbeat tick — the core execution unit
# ---------------------------------------------------------------------------


async def execute_tick(
    state: HeartbeatState,
    evaluate_fn: Any | None = None,
    db_path: str = "kaits.db",
    standing_registry: StandingTaskRegistry | None = None,
) -> str:
    """Execute a single heartbeat tick for an agent.

    The tick:
    1. Logs a heartbeat_tick event
    2. Calls the evaluate function (if provided) to check if action is needed
    3. Executes any due standing tasks (if a registry is provided)
    4. If no action needed and no standing tasks ran, logs heartbeat_ok and returns "ok"
    5. If action needed or standing tasks ran, returns a result string

    Args:
        state: The agent's heartbeat runtime state.
        evaluate_fn: Optional async callable(agent_name, db_path) -> str | None.
            Returns None if no action needed, or a string describing the action taken.
        db_path: Database path for event logging.
        standing_registry: Optional registry of standing tasks to check on each tick.

    Returns:
        "ok" if no action was needed, or a result string describing what ran.
    """
    config = state.config
    now = datetime.now(UTC)

    # Check active hours
    if config.active_hours is not None:
        start_h, end_h = config.active_hours
        current_h = now.hour
        if start_h <= end_h:
            if not (start_h <= current_h < end_h):
                logger.debug("Agent %s: outside active hours, skipping tick", config.agent_name)
                return "skipped"
        else:  # overnight window (e.g., 22-06)
            if end_h <= current_h < start_h:
                logger.debug("Agent %s: outside active hours, skipping tick", config.agent_name)
                return "skipped"

    # Check TTL
    elapsed = (now - state.started_at).total_seconds()
    if elapsed > config.max_ttl_seconds:
        logger.info("Agent %s: heartbeat TTL expired after %.0f hours", config.agent_name, elapsed / 3600)
        state._running = False
        return "expired"

    # Log tick event
    append_event(
        EVENT_HEARTBEAT_TICK,
        source=config.agent_name,
        agent_id=config.agent_name,
        payload={"tick_number": state.tick_count + 1, "interval": config.interval_seconds},
        db_path=db_path,
    )

    state.tick_count += 1
    state.last_tick_at = now

    # Evaluate
    result: str | None = None
    if evaluate_fn is not None:
        try:
            result = await evaluate_fn(config.agent_name, db_path)
        except Exception:
            logger.exception("Agent %s: evaluation failed on tick %d", config.agent_name, state.tick_count)
            result = "error"

    # Execute due standing tasks (independent of evaluate_fn result)
    standing_results: list[str] = []
    if standing_registry is not None:
        try:
            standing_results = await execute_standing_tasks(config.agent_name, standing_registry, db_path)
        except Exception:
            logger.exception(
                "Agent %s: standing task execution failed on tick %d",
                config.agent_name,
                state.tick_count,
            )

    if result is None and not standing_results:
        # HEARTBEAT_OK — nothing to do (silently logged, not surfaced to user)
        append_event(
            EVENT_HEARTBEAT_OK,
            source=config.agent_name,
            agent_id=config.agent_name,
            payload={"tick_number": state.tick_count},
            db_path=db_path,
        )
        state.ok_count += 1
        return "ok"

    if result is None and standing_results:
        return "standing:" + "; ".join(standing_results)

    if standing_results:
        return f"{result}; standing:" + "; ".join(standing_results)

    return result


# ---------------------------------------------------------------------------
# Scheduler — manages multiple agent heartbeats
# ---------------------------------------------------------------------------


class HeartbeatScheduler:
    """Manages heartbeat loops for multiple automation agents.

    Usage::

        scheduler = HeartbeatScheduler(db_path="kaits.db")
        scheduler.register(HeartbeatConfig(agent_name="monitor", interval_seconds=600))
        await scheduler.start()
        # ... later ...
        await scheduler.stop()
    """

    def __init__(
        self,
        db_path: str = "kaits.db",
        standing_registry: StandingTaskRegistry | None = None,
    ) -> None:
        self._db_path = db_path
        self._standing_registry = standing_registry
        self._states: dict[str, HeartbeatState] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._evaluate_fns: dict[str, Any] = {}

    def register(
        self,
        config: HeartbeatConfig,
        evaluate_fn: Any | None = None,
    ) -> None:
        """Register an agent for heartbeat scheduling."""
        self._states[config.agent_name] = HeartbeatState(config=config)
        if evaluate_fn is not None:
            self._evaluate_fns[config.agent_name] = evaluate_fn
        logger.info(
            "Registered heartbeat for %s (interval=%ds, ttl=%dh)",
            config.agent_name,
            config.interval_seconds,
            config.max_ttl_seconds // 3600,
        )

    def unregister(self, agent_name: str) -> None:
        """Remove an agent from the scheduler."""
        self._states.pop(agent_name, None)
        self._evaluate_fns.pop(agent_name, None)
        task = self._tasks.pop(agent_name, None)
        if task is not None and not task.done():
            task.cancel()

    async def start(self) -> None:
        """Start heartbeat loops for all registered agents."""
        for name, state in self._states.items():
            if name not in self._tasks or self._tasks[name].done():
                state._running = True
                self._tasks[name] = asyncio.create_task(
                    self._run_loop(name),
                    name=f"heartbeat-{name}",
                )
        logger.info("Heartbeat scheduler started with %d agents", len(self._tasks))

    async def stop(self) -> None:
        """Stop all heartbeat loops gracefully."""
        for name, task in self._tasks.items():
            if not task.done():
                self._states[name]._running = False
                task.cancel()
        # Wait for all tasks to finish
        if self._tasks:
            await asyncio.gather(*self._tasks.values(), return_exceptions=True)
        self._tasks.clear()
        logger.info("Heartbeat scheduler stopped")

    def get_state(self, agent_name: str) -> HeartbeatState | None:
        """Get the current heartbeat state for an agent."""
        return self._states.get(agent_name)

    @property
    def active_agents(self) -> list[str]:
        """Names of agents with active heartbeat loops."""
        return [name for name, task in self._tasks.items() if not task.done()]

    async def _run_loop(self, agent_name: str) -> None:
        """Run the heartbeat loop for a single agent."""
        state = self._states[agent_name]
        evaluate_fn = self._evaluate_fns.get(agent_name)

        logger.info("Starting heartbeat loop for %s", agent_name)

        try:
            while state._running:
                result = await execute_tick(
                    state,
                    evaluate_fn,
                    self._db_path,
                    standing_registry=self._standing_registry,
                )

                if result == "expired":
                    break

                # Sleep until next tick
                await asyncio.sleep(state.config.interval_seconds)
        except asyncio.CancelledError:
            logger.info("Heartbeat loop cancelled for %s", agent_name)
        except Exception:
            logger.exception("Heartbeat loop crashed for %s", agent_name)
        finally:
            state._running = False
            logger.info(
                "Heartbeat loop ended for %s: %d ticks, %d ok",
                agent_name,
                state.tick_count,
                state.ok_count,
            )


def config_for_autonomy(agent_name: str, autonomy: str) -> HeartbeatConfig:
    """Create a HeartbeatConfig with defaults based on autonomy level."""
    interval = DEFAULT_INTERVALS.get(autonomy, DEFAULT_INTERVALS["guided"])
    return HeartbeatConfig(
        agent_name=agent_name,
        interval_seconds=interval,
    )

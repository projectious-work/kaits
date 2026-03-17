"""Sync state — Reflex state for the event log sync panel (BACK-050)."""

from __future__ import annotations

import asyncio
import logging
import sqlite3

import reflex as rx

from kaits.config import settings
from kaits.materializer import get_last_sync, init_sync_state, run_sync

logger = logging.getLogger(__name__)


class SyncState(rx.State):
    """State for the event log sync panel."""

    last_sync_time: str = ""
    sync_result: dict[str, str] = {}  # keys: task_summary, agent_activity, standup
    syncing: bool = False

    # DB path (not a Reflex var — used internally)
    _db_path: str = settings.db_path

    async def on_load(self) -> None:
        """Load last sync time."""
        try:
            await asyncio.to_thread(init_sync_state, self._db_path)
            ts = await asyncio.to_thread(get_last_sync, self._db_path)
            self.last_sync_time = ts if ts != "1970-01-01T00:00:00.000Z" else "Never"
        except (sqlite3.DatabaseError, OSError):
            logger.exception("Failed to load last sync time")
            self.last_sync_time = "Unknown"

    async def run_sync(self) -> None:
        """Trigger a manual sync and update results."""
        self.syncing = True
        yield
        try:
            result = await asyncio.to_thread(run_sync, self._db_path)
            self.sync_result = result
            ts = await asyncio.to_thread(get_last_sync, self._db_path)
            self.last_sync_time = ts[:16].replace("T", " ") if ts and ts != "1970-01-01T00:00:00.000Z" else "Never"
        except (sqlite3.DatabaseError, OSError):
            logger.exception("Sync failed")
            self.sync_result = {
                "task_summary": "",
                "agent_activity": "",
                "standup": "Sync failed. Check logs.",
            }
        finally:
            self.syncing = False

    # Explicit setters (Reflex 0.8.9 — deprecated auto-setters)
    def set_last_sync_time(self, value: str) -> None:
        self.last_sync_time = value

    def set_syncing(self, value: bool) -> None:
        self.syncing = value

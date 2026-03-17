"""Notification state — tracks items needing human attention (BACK-039, DEC-026).

Counts tasks that require review (requires_human_review + active status) and
tasks in 'paused' status (agents waiting for human input). These counts drive
the attention badge in the sidebar and agent card indicators.
"""

import asyncio
import logging
import sqlite3

import reflex as rx

from kaits.config import settings

logger = logging.getLogger(__name__)


def _count_review_tasks(db_path: str) -> int:
    """Count tasks with requires_human_review=True and status in (ready, in_review)."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        cursor = conn.execute(
            """
            SELECT COUNT(*) FROM tasks
            WHERE requires_human_review = 1
              AND status IN ('ready', 'in_review')
            """
        )
        row = cursor.fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


def _count_paused_tasks(db_path: str) -> int:
    """Count tasks with status='paused' (agents waiting for human input)."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        cursor = conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'paused'")
        row = cursor.fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


def _count_review_tasks_for_target(target: str, db_path: str) -> int:
    """Count tasks needing review where target matches a specific agent."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        cursor = conn.execute(
            """
            SELECT COUNT(*) FROM tasks
            WHERE target = ?
              AND (
                    (requires_human_review = 1 AND status IN ('ready', 'in_review'))
                    OR status = 'paused'
              )
            """,
            (target,),
        )
        row = cursor.fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


class NotificationState(rx.State):
    """Tracks items needing human attention (BACK-039)."""

    # Private counts (refreshed from DB)
    _review_task_count: int = 0
    _pending_approval_count: int = 0  # tasks paused, waiting for human input

    # DB path — set from settings singleton at initialisation
    _db_path: str = settings.db_path

    # --- Computed vars -------------------------------------------------------

    @rx.var
    def total_attention_count(self) -> int:
        """Total items needing human attention."""
        return self._review_task_count + self._pending_approval_count

    @rx.var
    def has_notifications(self) -> bool:
        """True when at least one item needs attention."""
        return self.total_attention_count > 0

    @rx.var
    def review_task_count(self) -> str:
        """String count of tasks needing review."""
        return str(self._review_task_count)

    @rx.var
    def pending_approval_count(self) -> str:
        """String count of paused tasks waiting for human input."""
        return str(self._pending_approval_count)

    @rx.var
    def attention_badge_text(self) -> str:
        """Text for the notification badge."""
        return str(self.total_attention_count)

    # --- Setters -------------------------------------------------------------

    def set_review_task_count(self, value: int) -> None:
        """Set the review task count."""
        self._review_task_count = value

    def set_pending_approval_count(self, value: int) -> None:
        """Set the pending approval count."""
        self._pending_approval_count = value

    # --- Actions -------------------------------------------------------------

    async def refresh(self) -> None:
        """Refresh notification counts from DB.

        - Count tasks with requires_human_review=True and status in (ready, in_review)
        - Count tasks with status='paused' (agents waiting for human input)
        """
        try:
            review_count = await asyncio.to_thread(_count_review_tasks, self._db_path)
            paused_count = await asyncio.to_thread(_count_paused_tasks, self._db_path)
        except sqlite3.DatabaseError:
            logger.exception("Failed to refresh notification counts")
            return

        self._review_task_count = review_count
        self._pending_approval_count = paused_count

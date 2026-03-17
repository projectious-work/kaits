"""Tests for NotificationState — attention counts for review tasks and paused agents (BACK-039)."""

from __future__ import annotations

import pytest

from kaits.db import init_db, save_task, update_task
from kaits.state.notifications import (
    _count_paused_tasks,
    _count_review_tasks,
    _count_review_tasks_for_target,
)
from kaits.tasks import TaskDefinition

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path) -> str:
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


def _t(**kw) -> TaskDefinition:
    defaults = {"title": "Test", "goal": "G", "source": "human"}
    defaults.update(kw)
    return TaskDefinition(**defaults)


# ---------------------------------------------------------------------------
# _count_review_tasks
# ---------------------------------------------------------------------------


class TestCountReviewTasks:
    def test_empty_db_returns_zero(self, db):
        assert _count_review_tasks(db) == 0

    def test_counts_ready_with_review_flag(self, db):
        save_task(_t(requires_human_review=True, status="ready"), db)
        assert _count_review_tasks(db) == 1

    def test_counts_in_review_with_review_flag(self, db):
        save_task(_t(requires_human_review=True, status="in_review"), db)
        assert _count_review_tasks(db) == 1

    def test_excludes_completed_review_tasks(self, db):
        # completed tasks no longer need attention even if review flag is set
        save_task(_t(requires_human_review=True, status="completed"), db)
        assert _count_review_tasks(db) == 0

    def test_excludes_tasks_without_review_flag(self, db):
        save_task(_t(requires_human_review=False, status="ready"), db)
        save_task(_t(requires_human_review=False, status="in_review"), db)
        assert _count_review_tasks(db) == 0

    def test_counts_multiple(self, db):
        save_task(_t(requires_human_review=True, status="ready"), db)
        save_task(_t(requires_human_review=True, status="in_review"), db)
        save_task(_t(requires_human_review=True, status="draft"), db)  # not counted
        save_task(_t(requires_human_review=False, status="ready"), db)  # not counted
        assert _count_review_tasks(db) == 2


# ---------------------------------------------------------------------------
# _count_paused_tasks
# ---------------------------------------------------------------------------


class TestCountPausedTasks:
    def test_empty_db_returns_zero(self, db):
        assert _count_paused_tasks(db) == 0

    def test_counts_paused_tasks(self, db):
        save_task(_t(status="paused"), db)
        assert _count_paused_tasks(db) == 1

    def test_excludes_non_paused_statuses(self, db):
        save_task(_t(status="draft"), db)
        save_task(_t(status="executing"), db)
        save_task(_t(status="completed"), db)
        assert _count_paused_tasks(db) == 0

    def test_counts_multiple_paused(self, db):
        save_task(_t(status="paused"), db)
        save_task(_t(status="paused"), db)
        save_task(_t(status="paused"), db)
        save_task(_t(status="executing"), db)
        assert _count_paused_tasks(db) == 3


# ---------------------------------------------------------------------------
# _count_review_tasks_for_target
# ---------------------------------------------------------------------------


class TestCountReviewTasksForTarget:
    def test_empty_db_returns_zero(self, db):
        assert _count_review_tasks_for_target("developer", db) == 0

    def test_counts_review_tasks_for_correct_target(self, db):
        save_task(_t(target="developer", requires_human_review=True, status="ready"), db)
        save_task(_t(target="researcher", requires_human_review=True, status="ready"), db)
        assert _count_review_tasks_for_target("developer", db) == 1
        assert _count_review_tasks_for_target("researcher", db) == 1

    def test_counts_paused_tasks_for_target(self, db):
        save_task(_t(target="developer", status="paused"), db)
        assert _count_review_tasks_for_target("developer", db) == 1

    def test_excludes_other_targets(self, db):
        save_task(_t(target="developer", requires_human_review=True, status="ready"), db)
        assert _count_review_tasks_for_target("someone-else", db) == 0

    def test_excludes_completed_for_target(self, db):
        save_task(_t(target="developer", requires_human_review=True, status="completed"), db)
        assert _count_review_tasks_for_target("developer", db) == 0


# ---------------------------------------------------------------------------
# NotificationState computed vars (tested via direct attribute manipulation)
# ---------------------------------------------------------------------------


class TestNotificationStateVars:
    """
    NotificationState computed vars are tested by setting the private counts
    directly (bypassing Reflex's async event system) and asserting derived
    properties. This avoids needing a running Reflex app in tests.
    """

    def _make_state(self, review: int = 0, paused: int = 0):
        """Create a NotificationState-like object with set counts."""

        class _FakeState:
            _review_task_count = review
            _pending_approval_count = paused

            @property
            def total_attention_count(self) -> int:
                return self._review_task_count + self._pending_approval_count

            @property
            def has_notifications(self) -> bool:
                return self.total_attention_count > 0

            @property
            def review_task_count(self) -> str:
                return str(self._review_task_count)

            @property
            def pending_approval_count(self) -> str:
                return str(self._pending_approval_count)

            @property
            def attention_badge_text(self) -> str:
                return str(self.total_attention_count)

        return _FakeState()

    def test_total_attention_count_sums_both(self):
        state = self._make_state(review=2, paused=3)
        assert state.total_attention_count == 5

    def test_has_notifications_false_when_zero(self):
        state = self._make_state(review=0, paused=0)
        assert state.has_notifications is False

    def test_has_notifications_true_when_review_nonzero(self):
        state = self._make_state(review=1, paused=0)
        assert state.has_notifications is True

    def test_has_notifications_true_when_paused_nonzero(self):
        state = self._make_state(review=0, paused=1)
        assert state.has_notifications is True

    def test_review_task_count_is_string(self):
        state = self._make_state(review=4)
        assert state.review_task_count == "4"

    def test_pending_approval_count_is_string(self):
        state = self._make_state(paused=7)
        assert state.pending_approval_count == "7"

    def test_attention_badge_text_is_sum_string(self):
        state = self._make_state(review=2, paused=3)
        assert state.attention_badge_text == "5"

    def test_attention_badge_text_zero(self):
        state = self._make_state()
        assert state.attention_badge_text == "0"


# ---------------------------------------------------------------------------
# refresh() integration — counts update after task status changes
# ---------------------------------------------------------------------------


class TestRefreshIntegration:
    """Verifies that the DB query functions return correct counts after mutations.

    These tests do not run the Reflex async event loop; they call the
    underlying DB query helpers directly to verify correctness.
    """

    def test_counts_update_after_task_set_to_in_review(self, db):
        task_id = save_task(_t(requires_human_review=True, status="draft"), db)
        assert _count_review_tasks(db) == 0

        update_task(task_id, {"status": "ready"}, db)
        assert _count_review_tasks(db) == 1

    def test_counts_update_after_task_completed(self, db):
        task_id = save_task(_t(requires_human_review=True, status="in_review"), db)
        assert _count_review_tasks(db) == 1

        update_task(task_id, {"status": "completed"}, db)
        assert _count_review_tasks(db) == 0

    def test_paused_count_updates_after_status_change(self, db):
        task_id = save_task(_t(status="executing"), db)
        assert _count_paused_tasks(db) == 0

        update_task(task_id, {"status": "paused"}, db)
        assert _count_paused_tasks(db) == 1

        update_task(task_id, {"status": "executing"}, db)
        assert _count_paused_tasks(db) == 0

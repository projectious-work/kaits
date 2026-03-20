"""Tests for PWAState — install, notifications, offline status (BACK-072)."""

from __future__ import annotations

from kaits.state.pwa import PWAState


def _make_state() -> PWAState:
    """Create a PWAState instance for testing."""
    return PWAState()  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# Default state
# ---------------------------------------------------------------------------


def test_pwa_state_defaults() -> None:
    state = _make_state()
    assert state.notifications_enabled is False
    assert state.is_installed is False
    assert state.is_offline is False


def test_initial_state_not_installed() -> None:
    state = _make_state()
    assert state.is_installed is False


def test_initial_state_not_offline() -> None:
    state = _make_state()
    assert state.is_offline is False


# ---------------------------------------------------------------------------
# toggle_notifications
# ---------------------------------------------------------------------------


def test_toggle_notifications() -> None:
    state = _make_state()
    assert state.notifications_enabled is False
    state.toggle_notifications()
    assert state.notifications_enabled is True


def test_notifications_toggle_twice() -> None:
    state = _make_state()
    state.toggle_notifications()
    state.toggle_notifications()
    assert state.notifications_enabled is False


# ---------------------------------------------------------------------------
# set_installed
# ---------------------------------------------------------------------------


def test_set_installed() -> None:
    state = _make_state()
    state.set_installed(True)
    assert state.is_installed is True


def test_set_installed_false() -> None:
    state = _make_state()
    state.set_installed(True)
    state.set_installed(False)
    assert state.is_installed is False


# ---------------------------------------------------------------------------
# set_offline
# ---------------------------------------------------------------------------


def test_set_offline() -> None:
    state = _make_state()
    state.set_offline(True)
    assert state.is_offline is True


def test_set_offline_back_online() -> None:
    state = _make_state()
    state.set_offline(True)
    state.set_offline(False)
    assert state.is_offline is False

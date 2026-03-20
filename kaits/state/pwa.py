"""PWA state — install prompt, notification permissions, online status (BACK-072)."""

import logging

import reflex as rx

logger = logging.getLogger(__name__)


class PWAState(rx.State):
    """PWA-related state — install prompt, notification permissions, online status."""

    notifications_enabled: bool = False
    is_installed: bool = False
    is_offline: bool = False

    def toggle_notifications(self) -> None:
        """Toggle notification preference."""
        self.notifications_enabled = not self.notifications_enabled

    def set_installed(self, value: bool) -> None:
        """Mark PWA as installed."""
        self.is_installed = value

    def set_offline(self, value: bool) -> None:
        """Update online/offline status."""
        self.is_offline = value

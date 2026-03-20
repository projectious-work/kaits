"""PWA install prompt banner and beforeinstallprompt listener (BACK-072)."""

import logging

import reflex as rx

from kaits.state.pwa import PWAState

logger = logging.getLogger(__name__)


def pwa_install_banner() -> rx.Component:
    """Install prompt banner — shown when PWA is installable but not yet installed."""
    return rx.cond(
        ~PWAState.is_installed,
        rx.flex(
            rx.icon("download", size=16),
            rx.text("Install kaits for quick access", size="1"),
            rx.button(
                "Install",
                size="1",
                variant="soft",
                on_click=rx.call_script("if(window._kaitsInstallPrompt){window._kaitsInstallPrompt.prompt()}"),
            ),
            rx.icon_button(
                rx.icon("x", size=12),
                size="1",
                variant="ghost",
                on_click=PWAState.set_installed(True),  # dismiss = treat as installed
                aria_label="Dismiss",
            ),
            spacing="2",
            align="center",
            padding="8px 16px",
            bg="var(--accent-3)",
            border_bottom="1px solid var(--accent-5)",
            width="100%",
        ),
        rx.fragment(),
    )


def pwa_install_listener() -> rx.Component:
    """Script to capture the beforeinstallprompt event for deferred install."""
    return rx.script("""
        window._kaitsInstallPrompt = null;
        window.addEventListener('beforeinstallprompt', (e) => {
            e.preventDefault();
            window._kaitsInstallPrompt = e;
        });
        window.addEventListener('appinstalled', () => {
            window._kaitsInstallPrompt = null;
        });
    """)

"""PWA support helpers — head meta tags, SW registration, notification script (BACK-072)."""

import logging

import reflex as rx

logger = logging.getLogger(__name__)


def pwa_head_meta() -> rx.Component:
    """Return a fragment with PWA meta tags and SW registration for <head>."""
    return rx.fragment(
        rx.el.link(rel="manifest", href="/manifest.json"),
        rx.el.meta(name="theme-color", content="#3b82f6"),
        rx.el.meta(name="apple-mobile-web-app-capable", content="yes"),
        rx.el.meta(name="apple-mobile-web-app-status-bar-style", content="black-translucent"),
        rx.el.link(rel="apple-touch-icon", href="/icons/icon-192.svg"),
        rx.script("""
            if ('serviceWorker' in navigator) {
                window.addEventListener('load', () => {
                    navigator.serviceWorker.register('/sw.js')
                        .then(reg => console.log('SW registered:', reg.scope))
                        .catch(err => console.warn('SW registration failed:', err));
                });
            }
        """),
    )


def notification_script() -> rx.Component:
    """Return a script component with notification helper functions."""
    return rx.script("""
        window.kaitsNotify = async function(title, body, icon) {
            if (!('Notification' in window)) return false;
            if (Notification.permission === 'default') {
                await Notification.requestPermission();
            }
            if (Notification.permission === 'granted') {
                new Notification(title, {body: body, icon: icon || '/icons/icon-192.svg'});
                return true;
            }
            return false;
        };
    """)

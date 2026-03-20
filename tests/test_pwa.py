"""Tests for PWA support — manifest, service worker, offline page, icons, components (BACK-072)."""

from __future__ import annotations

import json
from pathlib import Path

import reflex as rx

ASSETS_DIR = Path(__file__).parent.parent / "assets"


# ---------------------------------------------------------------------------
# Component factory tests
# ---------------------------------------------------------------------------


def test_pwa_head_meta_returns_fragment() -> None:
    from kaits.pwa import pwa_head_meta

    component = pwa_head_meta()
    assert isinstance(component, rx.Component)


def test_notification_script_returns_component() -> None:
    from kaits.pwa import notification_script

    component = notification_script()
    assert isinstance(component, rx.Component)


def test_pwa_install_banner_returns_component() -> None:
    from kaits.components.pwa_install import pwa_install_banner

    component = pwa_install_banner()
    assert isinstance(component, rx.Component)


def test_pwa_install_listener_returns_component() -> None:
    from kaits.components.pwa_install import pwa_install_listener

    component = pwa_install_listener()
    assert isinstance(component, rx.Component)


# ---------------------------------------------------------------------------
# Static asset existence tests
# ---------------------------------------------------------------------------


def test_manifest_json_valid() -> None:
    manifest_path = ASSETS_DIR / "manifest.json"
    assert manifest_path.exists(), "assets/manifest.json not found"
    data = json.loads(manifest_path.read_text())

    # Required PWA fields
    assert "name" in data
    assert "short_name" in data
    assert "start_url" in data
    assert "display" in data
    assert "icons" in data
    assert len(data["icons"]) >= 1

    # Verify icon entries have required fields
    for icon in data["icons"]:
        assert "src" in icon
        assert "sizes" in icon
        assert "type" in icon


def test_sw_js_exists() -> None:
    sw_path = ASSETS_DIR / "sw.js"
    assert sw_path.exists(), "assets/sw.js not found"
    content = sw_path.read_text()
    assert "CACHE_NAME" in content
    assert "install" in content
    assert "activate" in content
    assert "fetch" in content


def test_offline_html_exists() -> None:
    offline_path = ASSETS_DIR / "offline.html"
    assert offline_path.exists(), "assets/offline.html not found"
    content = offline_path.read_text()
    assert "offline" in content.lower()
    assert "<!DOCTYPE html>" in content or "<!doctype html>" in content.lower()


def test_icons_exist() -> None:
    icon_192 = ASSETS_DIR / "icons" / "icon-192.svg"
    icon_512 = ASSETS_DIR / "icons" / "icon-512.svg"
    assert icon_192.exists(), "assets/icons/icon-192.svg not found"
    assert icon_512.exists(), "assets/icons/icon-512.svg not found"

    # Basic SVG validity check
    for icon_path in (icon_192, icon_512):
        content = icon_path.read_text()
        assert "<svg" in content
        assert "</svg>" in content

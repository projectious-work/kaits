#!/usr/bin/env python3
"""Take a screenshot of the running Reflex app using Playwright."""

import sys

from playwright.sync_api import sync_playwright


def take_screenshot(
    url: str = "http://localhost:3000", output: str = "/workspace/screenshot.png", wait_ms: int = 3000
) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(url, wait_until="networkidle", timeout=30000)
        # Extra wait for Reflex hydration / WebSocket state sync
        page.wait_for_timeout(wait_ms)
        page.screenshot(path=output, full_page=False)
        print(f"Screenshot saved to {output}")
        browser.close()


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000"
    output = sys.argv[2] if len(sys.argv) > 2 else "/workspace/screenshot.png"
    take_screenshot(url, output)

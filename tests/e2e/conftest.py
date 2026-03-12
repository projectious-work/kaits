"""E2E test fixtures — manages the Reflex dev server lifecycle."""

from __future__ import annotations

import os
import socket
import subprocess
import time
from collections.abc import Generator

import pytest


def _port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    """Check if a TCP port is accepting connections."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


@pytest.fixture(scope="session")
def reflex_server() -> Generator[str]:
    """Start the Reflex dev server and yield the base URL.

    The server runs for the entire test session and is torn down at the end.
    """
    if _port_open("localhost", 3000):
        # Server already running (e.g., started manually) — reuse it
        yield "http://localhost:3000"
        return

    env: dict[str, str] = os.environ.copy()
    env["ANTHROPIC_API_KEY"] = env.get("ANTHROPIC_API_KEY", "test-dummy-key")

    proc: subprocess.Popen[bytes] = subprocess.Popen(
        ["uv", "run", "reflex", "run", "--env", "dev", "--loglevel", "warning"],
        cwd="/workspace",
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    # Wait for the frontend to become available
    deadline: float = time.monotonic() + 120  # 2 min max (first run compiles React)
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            output = proc.stdout.read().decode() if proc.stdout else ""
            pytest.fail(f"Reflex server exited unexpectedly (code {proc.returncode}):\n{output}")
        if _port_open("localhost", 3000):
            break
        time.sleep(2)
    else:
        proc.terminate()
        pytest.fail("Reflex server did not start within 120 seconds")

    # Extra wait for Reflex to fully initialize WebSocket backend
    time.sleep(5)

    yield "http://localhost:3000"

    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


@pytest.fixture
def app_page(page, reflex_server: str):
    """Navigate to the app and wait for Reflex hydration."""
    page.goto(reflex_server, wait_until="networkidle", timeout=30000)
    page.wait_for_timeout(3000)  # Reflex WebSocket hydration
    return page

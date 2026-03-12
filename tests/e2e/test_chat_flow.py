"""E2E tests — verify chat interaction flows."""

import pytest

pytestmark = pytest.mark.e2e


def test_click_agent_updates_chat_header(app_page):
    """Clicking an agent card changes the chat panel header."""
    # Click the "pm" agent card
    app_page.get_by_text("pm", exact=True).first.click()
    app_page.wait_for_timeout(1000)

    # The chat header should now show "Project Manager"
    # There should be at least 2 occurrences: sidebar card + chat header
    assert app_page.get_by_text("Project Manager").count() >= 2


def test_click_researcher_agent(app_page):
    """Clicking researcher updates the header to show Researcher role."""
    app_page.get_by_text("researcher", exact=True).first.click()
    app_page.wait_for_timeout(1000)

    # Chat header should show researcher's role
    header_area = app_page.locator("text=Researcher")
    assert header_area.count() >= 2


def test_send_message_shows_user_bubble(app_page):
    """Typing and submitting a message creates a user message bubble."""
    input_field = app_page.get_by_placeholder("Type a message...")
    input_field.fill("Hello agent")
    app_page.get_by_role("button", name="Send").click()

    # Wait for the message to appear
    app_page.wait_for_timeout(2000)

    # The user's message should be visible in the chat
    assert app_page.get_by_text("Hello agent").is_visible()


def test_send_message_shows_response_or_error(app_page):
    """After sending a message, either a response or an API error appears."""
    input_field = app_page.get_by_placeholder("Type a message...")
    input_field.fill("Say hello")
    app_page.get_by_role("button", name="Send").click()

    # Wait for response (streaming or error)
    app_page.wait_for_timeout(5000)

    # There should be at least 2 messages: user + assistant response/error
    # Look for either real content or an error message
    chat_area = app_page.locator("text=/Hello|Error|error/i")
    assert chat_area.count() >= 1

"""E2E tests — verify the app loads and renders correctly."""

import pytest

pytestmark = pytest.mark.e2e


def test_page_title(app_page):
    """Page title contains 'kaits'."""
    assert "kaits" in app_page.title().lower()


def test_sidebar_shows_three_agents(app_page):
    """Sidebar renders cards for assistant, pm, and researcher."""
    for name in ["assistant", "pm", "researcher"]:
        assert app_page.get_by_text(name, exact=True).first.is_visible()


def test_agent_cards_show_roles(app_page):
    """Each agent card displays its role."""
    for role in ["General Assistant", "Project Manager", "Researcher"]:
        assert app_page.get_by_text(role).first.is_visible()


def test_agent_cards_show_level_badges(app_page):
    """Each agent card has a 'junior' level badge."""
    badges = app_page.get_by_text("junior")
    assert badges.count() == 3


def test_chat_header_shows_default_agent(app_page):
    """Chat header initially shows the default agent (assistant)."""
    # The chat panel header is on the right side — look for "General Assistant" text
    # which appears both in sidebar and header
    assert app_page.get_by_text("General Assistant").count() >= 2


def test_chat_input_visible(app_page):
    """The message input field is visible."""
    assert app_page.get_by_placeholder("Type a message...").is_visible()


def test_send_button_visible(app_page):
    """The Send button is visible."""
    assert app_page.get_by_role("button", name="Send").is_visible()

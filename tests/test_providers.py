"""Tests for the provider registry and provider implementations."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaits.providers import (
    AnthropicProvider,
    OpenAIProvider,
    Provider,
    ProviderError,
    _parse_sse_line,
    get_provider,
)


# ---------------------------------------------------------------------------
# _parse_sse_line unit tests
# ---------------------------------------------------------------------------


class TestParseSSELine:
    def test_returns_content_from_valid_line(self):
        data = json.dumps({"choices": [{"delta": {"content": "Hello"}}]})
        assert _parse_sse_line(f"data: {data}") == "Hello"

    def test_returns_none_for_done_sentinel(self):
        assert _parse_sse_line("data: [DONE]") is None

    def test_returns_none_for_empty_line(self):
        assert _parse_sse_line("") is None

    def test_returns_none_for_non_data_line(self):
        assert _parse_sse_line("event: message") is None
        assert _parse_sse_line(": comment") is None

    def test_returns_none_when_content_is_null(self):
        data = json.dumps({"choices": [{"delta": {"content": None}}]})
        assert _parse_sse_line(f"data: {data}") is None

    def test_returns_none_when_choices_empty(self):
        data = json.dumps({"choices": []})
        assert _parse_sse_line(f"data: {data}") is None

    def test_returns_none_on_malformed_json(self):
        assert _parse_sse_line("data: {not valid json") is None

    def test_handles_role_only_delta(self):
        """Delta with only 'role' (first chunk) should return None."""
        data = json.dumps({"choices": [{"delta": {"role": "assistant"}}]})
        assert _parse_sse_line(f"data: {data}") is None

    def test_returns_empty_string_content(self):
        """An explicit empty string in content is returned as-is."""
        data = json.dumps({"choices": [{"delta": {"content": ""}}]})
        # Empty string is falsy but still a valid str — parse should return ""
        # Callers can filter empty strings; provider just yields them.
        result = _parse_sse_line(f"data: {data}")
        assert result == ""


# ---------------------------------------------------------------------------
# Provider registry
# ---------------------------------------------------------------------------


class TestGetProvider:
    def test_anthropic_returns_anthropic_provider(self):
        provider = get_provider("anthropic")
        assert isinstance(provider, AnthropicProvider)

    def test_openai_returns_openai_provider(self):
        provider = get_provider("openai")
        assert isinstance(provider, OpenAIProvider)

    def test_openai_compatible_returns_openai_provider(self):
        provider = get_provider("openai-compatible")
        assert isinstance(provider, OpenAIProvider)

    def test_openai_compatible_with_base_url(self):
        provider = get_provider("openai-compatible", base_url="http://localhost:11434/v1")
        assert isinstance(provider, OpenAIProvider)
        assert provider._base_url == "http://localhost:11434/v1"

    def test_openai_uses_default_base_url_when_none_provided(self):
        provider = get_provider("openai")
        assert isinstance(provider, OpenAIProvider)
        assert provider._base_url == "https://api.openai.com/v1"

    def test_unknown_provider_raises_provider_error(self):
        with pytest.raises(ProviderError, match="Unknown provider"):
            get_provider("groq")

    def test_provider_error_message_lists_supported_names(self):
        with pytest.raises(ProviderError) as exc_info:
            get_provider("mistral")
        msg = str(exc_info.value)
        assert "anthropic" in msg
        assert "openai" in msg
        assert "openai-compatible" in msg

    def test_all_returned_providers_implement_protocol(self):
        for name in ("anthropic", "openai", "openai-compatible"):
            provider = get_provider(name)
            assert isinstance(provider, Provider)


# ---------------------------------------------------------------------------
# AnthropicProvider
# ---------------------------------------------------------------------------


class TestAnthropicProvider:
    async def test_stream_yields_text_chunks(self, monkeypatch: pytest.MonkeyPatch):
        """AnthropicProvider.stream() yields chunks from the SDK text_stream."""
        chunks = ["Hello", " world"]

        class FakeTextStream:
            def __aiter__(self):
                return self

            _idx = 0

            async def __anext__(self):
                if self._idx >= len(chunks):
                    raise StopAsyncIteration
                val = chunks[self._idx]
                self._idx += 1
                return val

        class FakeStreamCtx:
            async def __aenter__(self):
                self.text_stream = FakeTextStream()
                return self

            async def __aexit__(self, *args):
                pass

        import anthropic as anthropic_mod

        mock_client = MagicMock()
        mock_client.messages.stream = MagicMock(return_value=FakeStreamCtx())
        mock_cls = MagicMock(return_value=mock_client)

        monkeypatch.setattr(anthropic_mod, "AsyncAnthropic", mock_cls)

        provider = AnthropicProvider()
        result: list[str] = []
        async for chunk in provider.stream(
            model="claude-haiku-4-5-20251001",
            system="You are helpful.",
            messages=[{"role": "user", "content": "hi"}],
        ):
            result.append(chunk)

        assert result == ["Hello", " world"]

    async def test_stream_passes_model_and_system_to_sdk(self, monkeypatch: pytest.MonkeyPatch):
        """Verifies the correct keyword arguments reach the SDK call."""
        import anthropic as anthropic_mod

        class EmptyStreamCtx:
            async def __aenter__(self):
                self.text_stream = self._empty()
                return self

            async def _empty(self):
                return
                yield  # pragma: no cover

            async def __aexit__(self, *args):
                pass

        mock_client = MagicMock()
        stream_mock = MagicMock(return_value=EmptyStreamCtx())
        mock_client.messages.stream = stream_mock
        monkeypatch.setattr(anthropic_mod, "AsyncAnthropic", MagicMock(return_value=mock_client))

        provider = AnthropicProvider()
        messages = [{"role": "user", "content": "ping"}]
        async for _ in provider.stream(
            model="claude-sonnet-4-5-20251001",
            system="Be precise.",
            messages=messages,
            max_tokens=1024,
        ):
            pass

        stream_mock.assert_called_once_with(
            model="claude-sonnet-4-5-20251001",
            max_tokens=1024,
            system="Be precise.",
            messages=messages,
        )

    async def test_stream_wraps_api_error_as_provider_error(self, monkeypatch: pytest.MonkeyPatch):
        """anthropic.APIError is caught and re-raised as ProviderError."""
        import anthropic as anthropic_mod

        class ErrorStreamCtx:
            async def __aenter__(self):
                raise anthropic_mod.APIConnectionError(request=MagicMock())

            async def __aexit__(self, *args):
                pass

        mock_client = MagicMock()
        mock_client.messages.stream = MagicMock(return_value=ErrorStreamCtx())
        monkeypatch.setattr(anthropic_mod, "AsyncAnthropic", MagicMock(return_value=mock_client))

        provider = AnthropicProvider()
        with pytest.raises(ProviderError):
            async for _ in provider.stream(
                model="claude-haiku-4-5-20251001",
                system="",
                messages=[{"role": "user", "content": "hi"}],
            ):
                pass


# ---------------------------------------------------------------------------
# OpenAIProvider
# ---------------------------------------------------------------------------


def _make_sse_response(chunks: list[str], status: int = 200):
    """Build a mock httpx streaming response for the given text chunks."""
    lines: list[str] = []
    for chunk in chunks:
        payload = json.dumps({"choices": [{"delta": {"content": chunk}}]})
        lines.append(f"data: {payload}")
    lines.append("data: [DONE]")

    async def aiter_lines():
        for line in lines:
            yield line

    mock_response = MagicMock()
    mock_response.status_code = status
    mock_response.aiter_lines = aiter_lines
    mock_response.aread = AsyncMock(return_value=b"error body")
    return mock_response


class TestOpenAIProvider:
    async def test_stream_yields_text_chunks(self, monkeypatch: pytest.MonkeyPatch):
        """OpenAIProvider.stream() parses SSE and yields content chunks."""
        chunks = ["Hello", " there"]
        mock_response = _make_sse_response(chunks)

        class FakeStreamCtx:
            async def __aenter__(self):
                return mock_response

            async def __aexit__(self, *args):
                pass

        mock_client_instance = MagicMock()
        mock_client_instance.stream = MagicMock(return_value=FakeStreamCtx())

        with patch("kaits.providers.httpx.AsyncClient", return_value=mock_client_instance):
            provider = OpenAIProvider()
            result: list[str] = []
            async for chunk in provider.stream(
                model="gpt-4o",
                system="You are helpful.",
                messages=[{"role": "user", "content": "hi"}],
            ):
                result.append(chunk)

        assert result == ["Hello", " there"]

    async def test_stream_sends_system_as_first_message(self, monkeypatch: pytest.MonkeyPatch):
        """System prompt is prepended to messages as a system-role entry."""
        mock_response = _make_sse_response([])

        class FakeStreamCtx:
            async def __aenter__(self):
                return mock_response

            async def __aexit__(self, *args):
                pass

        mock_client_instance = MagicMock()
        mock_client_instance.stream = MagicMock(return_value=FakeStreamCtx())

        with patch("kaits.providers.httpx.AsyncClient", return_value=mock_client_instance):
            provider = OpenAIProvider()
            async for _ in provider.stream(
                model="gpt-4o",
                system="Be concise.",
                messages=[{"role": "user", "content": "hello"}],
            ):
                pass

        _, kwargs = mock_client_instance.stream.call_args
        payload = kwargs["json"]
        assert payload["messages"][0] == {"role": "system", "content": "Be concise."}
        assert payload["messages"][1] == {"role": "user", "content": "hello"}
        assert payload["stream"] is True

    async def test_stream_uses_custom_base_url(self):
        """base_url is used as the endpoint prefix."""
        mock_response = _make_sse_response([])

        class FakeStreamCtx:
            async def __aenter__(self):
                return mock_response

            async def __aexit__(self, *args):
                pass

        mock_client_instance = MagicMock()
        mock_client_instance.stream = MagicMock(return_value=FakeStreamCtx())

        with patch("kaits.providers.httpx.AsyncClient", return_value=mock_client_instance):
            provider = OpenAIProvider(base_url="http://localhost:11434/v1")
            async for _ in provider.stream(
                model="llama3",
                system="",
                messages=[],
            ):
                pass

        _, kwargs = mock_client_instance.stream.call_args
        assert kwargs["url"] == "http://localhost:11434/v1/chat/completions"

    async def test_stream_raises_provider_error_on_non_200(self):
        """HTTP errors become ProviderError with the status code in the message."""
        mock_response = _make_sse_response([], status=401)

        class FakeStreamCtx:
            async def __aenter__(self):
                return mock_response

            async def __aexit__(self, *args):
                pass

        mock_client_instance = MagicMock()
        mock_client_instance.stream = MagicMock(return_value=FakeStreamCtx())

        with patch("kaits.providers.httpx.AsyncClient", return_value=mock_client_instance):
            provider = OpenAIProvider()
            with pytest.raises(ProviderError, match="401"):
                async for _ in provider.stream(
                    model="gpt-4o",
                    system="",
                    messages=[],
                ):
                    pass

    async def test_stream_raises_provider_error_on_http_error(self):
        """httpx.HTTPError is wrapped in ProviderError."""
        import httpx

        class FakeStreamCtx:
            async def __aenter__(self):
                raise httpx.ConnectError("connection refused")

            async def __aexit__(self, *args):
                pass

        mock_client_instance = MagicMock()
        mock_client_instance.stream = MagicMock(return_value=FakeStreamCtx())

        with patch("kaits.providers.httpx.AsyncClient", return_value=mock_client_instance):
            provider = OpenAIProvider()
            with pytest.raises(ProviderError, match="HTTP error"):
                async for _ in provider.stream(
                    model="gpt-4o",
                    system="",
                    messages=[],
                ):
                    pass

    async def test_stream_includes_auth_header_when_key_set(self, monkeypatch: pytest.MonkeyPatch):
        """Authorization header is sent when OPENAI_API_KEY is in the environment."""
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")

        mock_response = _make_sse_response([])

        class FakeStreamCtx:
            async def __aenter__(self):
                return mock_response

            async def __aexit__(self, *args):
                pass

        mock_client_instance = MagicMock()
        mock_client_instance.stream = MagicMock(return_value=FakeStreamCtx())

        with patch("kaits.providers.httpx.AsyncClient", return_value=mock_client_instance):
            provider = OpenAIProvider()
            async for _ in provider.stream(model="gpt-4o", system="", messages=[]):
                pass

        _, kwargs = mock_client_instance.stream.call_args
        assert kwargs["headers"]["Authorization"] == "Bearer sk-test-key"

    async def test_stream_omits_auth_header_when_no_key(self, monkeypatch: pytest.MonkeyPatch):
        """Authorization header is omitted when OPENAI_API_KEY is not set."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)

        mock_response = _make_sse_response([])

        class FakeStreamCtx:
            async def __aenter__(self):
                return mock_response

            async def __aexit__(self, *args):
                pass

        mock_client_instance = MagicMock()
        mock_client_instance.stream = MagicMock(return_value=FakeStreamCtx())

        with patch("kaits.providers.httpx.AsyncClient", return_value=mock_client_instance):
            provider = OpenAIProvider()
            async for _ in provider.stream(model="gpt-4o", system="", messages=[]):
                pass

        _, kwargs = mock_client_instance.stream.call_args
        assert "Authorization" not in kwargs["headers"]

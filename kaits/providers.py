"""Provider registry — maps provider names to async streaming client implementations.

All providers expose a single async generator method that yields text chunks.
This keeps ChatState provider-agnostic: swap a YAML field, get a different model.

Supported providers:
  - "anthropic"         — Anthropic Messages API via the official SDK
  - "openai"            — OpenAI Chat Completions API via httpx (no openai package)
  - "openai-compatible" — Any OpenAI-compatible endpoint (vLLM, Ollama, etc.) via httpx
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

import anthropic
import httpx

from kaits.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Streaming events
# ---------------------------------------------------------------------------


@dataclass
class StreamEvent:
    """A single event from an LLM provider stream.

    Attributes:
        type: Event type — one of ``"text"``, ``"tool_use_start"``,
            ``"tool_input_delta"``, or ``"tool_use_end"``.
        text: Text chunk (only populated when ``type == "text"``).
        tool_name: Name of the tool being called (populated on ``"tool_use_start"``).
        tool_id: Provider-assigned tool-use block ID (populated on ``"tool_use_start"``).
        tool_input: Partial JSON fragment for the tool input
            (populated on ``"tool_input_delta"``).
    """

    type: str
    text: str = field(default="")
    tool_name: str = field(default="")
    tool_id: str = field(default="")
    tool_input: str = field(default="")


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class ProviderError(Exception):
    """Raised when a provider encounters a non-recoverable error.

    The message is intended to be human-readable and suitable for display
    directly in the chat UI.
    """


# ---------------------------------------------------------------------------
# Protocol / base class
# ---------------------------------------------------------------------------


class Provider(ABC):
    """Abstract base for all LLM providers."""

    @abstractmethod
    def stream(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Return an async iterator that yields text chunks as they arrive.

        Args:
            model: Model identifier string (provider-specific format).
            system: System prompt sent before the conversation.
            messages: Conversation history as ``[{"role": ..., "content": ...}]``.
            max_tokens: Maximum number of tokens to generate.

        Yields:
            Plain text chunks in the order they are received from the API.

        Raises:
            ProviderError: On any non-retryable API or network error.
        """

    async def stream_with_tools(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamEvent]:
        """Stream with tool-use events. Default implementation wraps ``stream()``.

        Override in provider subclasses to emit granular ``StreamEvent`` objects
        for tool calls (``tool_use_start``, ``tool_input_delta``, ``tool_use_end``).
        The default wraps the plain text stream so callers can always use this method.

        Args:
            model: Model identifier string (provider-specific format).
            system: System prompt sent before the conversation.
            messages: Conversation history as ``[{"role": ..., "content": ...}]``.
            max_tokens: Maximum number of tokens to generate.

        Yields:
            :class:`StreamEvent` objects in the order they are received.

        Raises:
            ProviderError: On any non-retryable API or network error.
        """
        async for text in self.stream(model=model, system=system, messages=messages, max_tokens=max_tokens):
            yield StreamEvent(type="text", text=text)


# ---------------------------------------------------------------------------
# Anthropic provider
# ---------------------------------------------------------------------------


class AnthropicProvider(Provider):
    """Streams responses from the Anthropic Messages API."""

    async def stream(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        api_key = settings.anthropic_api_key
        if not api_key:
            raise ProviderError(
                "ANTHROPIC_API_KEY environment variable is not set. "
                "Please set it in your .env file or environment to use the Anthropic provider."
            )
        client = anthropic.AsyncAnthropic(api_key=api_key)
        try:
            async with client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except anthropic.APIError as exc:
            raise ProviderError(str(exc)) from exc

    async def stream_with_tools(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamEvent]:
        """Stream with tool-use events using the raw Anthropic event stream.

        Emits ``tool_use_start`` / ``tool_input_delta`` / ``tool_use_end`` events
        in addition to ``text`` events so callers can build a tool-use trace.

        Args:
            model: Anthropic model identifier (e.g. ``"claude-haiku-4-5-20251001"``).
            system: System prompt.
            messages: Conversation history.
            max_tokens: Maximum tokens to generate.

        Yields:
            :class:`StreamEvent` objects reflecting the raw SSE event stream.

        Raises:
            ProviderError: On any Anthropic API error.
        """
        api_key = settings.anthropic_api_key
        if not api_key:
            raise ProviderError(
                "ANTHROPIC_API_KEY environment variable is not set. "
                "Please set it in your .env file or environment to use the Anthropic provider."
            )
        client = anthropic.AsyncAnthropic(api_key=api_key)
        try:
            async with client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
            ) as stream:
                async for event in stream:
                    if event.type == "content_block_start":
                        if hasattr(event.content_block, "type") and event.content_block.type == "tool_use":
                            yield StreamEvent(
                                type="tool_use_start",
                                tool_name=event.content_block.name,
                                tool_id=event.content_block.id,
                            )
                    elif event.type == "content_block_delta":
                        if hasattr(event.delta, "type"):
                            if event.delta.type == "text_delta":
                                yield StreamEvent(type="text", text=event.delta.text)
                            elif event.delta.type == "input_json_delta":
                                yield StreamEvent(
                                    type="tool_input_delta",
                                    tool_input=event.delta.partial_json,
                                )
                    elif event.type == "content_block_stop":
                        yield StreamEvent(type="tool_use_end")
        except anthropic.APIError as exc:
            raise ProviderError(str(exc)) from exc


# ---------------------------------------------------------------------------
# OpenAI-compatible provider (httpx, no openai package)
# ---------------------------------------------------------------------------

_OPENAI_DEFAULT_BASE_URL = "https://api.openai.com/v1"


class OpenAIProvider(Provider):
    """Streams responses from any OpenAI-compatible Chat Completions endpoint.

    Used for both the official OpenAI API (``provider: openai``) and
    self-hosted services like vLLM or Ollama (``provider: openai-compatible``).

    The base URL defaults to ``https://api.openai.com/v1``.  Override via the
    ``base_url`` constructor argument (maps to ``model.base_url`` in YAML).

    API key lookup:
      - OpenAI official: reads ``OPENAI_API_KEY`` from the environment.
      - OpenAI-compatible: reads ``OPENAI_API_KEY`` if set; omits
        the ``Authorization`` header otherwise (many local servers need no key).
    """

    def __init__(self, base_url: str = _OPENAI_DEFAULT_BASE_URL) -> None:
        self._base_url = base_url.rstrip("/")

    async def stream(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        api_key = settings.openai_api_key
        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload: dict[str, Any] = {
            "model": model,
            "stream": True,
            "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, *messages],
        }

        url = f"{self._base_url}/chat/completions"

        try:
            async with httpx.AsyncClient(timeout=120) as client:  # noqa: SIM117
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    if response.status_code != 200:
                        body = await response.aread()
                        raise ProviderError(
                            f"OpenAI API returned HTTP {response.status_code}: {body.decode(errors='replace')}"
                        )
                    async for line in response.aiter_lines():
                        chunk = _parse_sse_line(line)
                        if chunk is not None:
                            yield chunk
        except httpx.HTTPError as exc:
            raise ProviderError(f"HTTP error communicating with {self._base_url}: {exc}") from exc


def _parse_sse_line(line: str) -> str | None:
    """Parse a single SSE line from the OpenAI streaming response.

    Returns the text chunk if the line contains content, ``None`` otherwise
    (empty lines, comments, ``data: [DONE]``, and lines without ``data:`` prefix
    are all silently skipped).
    """
    if not line.startswith("data: "):
        return None
    payload = line[6:]  # strip "data: "
    if payload.strip() == "[DONE]":
        return None
    try:
        data = json.loads(payload)
        choices = data.get("choices", [])
        if not choices:
            return None
        delta = choices[0].get("delta", {})
        content = delta.get("content")
        if content is None:
            return None
        return str(content)
    except (json.JSONDecodeError, KeyError, IndexError):
        logger.debug("Could not parse SSE line: %r", line)
        return None


# ---------------------------------------------------------------------------
# Claude Code provider (subscription path, DEC-026)
# ---------------------------------------------------------------------------


class ClaudeCodeProvider(Provider):
    """Streams responses via the Claude Agent SDK (subscription path).

    Uses the locally installed Claude Code CLI through the claude-agent-sdk
    Python package. This routes LLM calls through the user's Claude Max
    subscription rather than the API, avoiding per-token costs for
    human-interactive sessions (DEC-026).

    Falls back to AnthropicProvider if the SDK is not available.
    """

    def __init__(self) -> None:
        self._sdk_available: bool | None = None

    def _check_sdk(self) -> bool:
        """Lazy-check if claude-agent-sdk is installed."""
        if self._sdk_available is None:
            try:
                import claude_agent_sdk  # noqa: F401

                self._sdk_available = True
            except ImportError:
                self._sdk_available = False
        return self._sdk_available

    async def stream(  # type: ignore[override]
        self,
        *,
        model: str,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        if not self._check_sdk():
            logger.warning(
                "claude-agent-sdk not installed — falling back to Anthropic API provider. "
                "Install with: uv add claude-agent-sdk"
            )
            async for chunk in AnthropicProvider().stream(
                model=model, system=system, messages=messages, max_tokens=max_tokens
            ):
                yield chunk
            return

        from claude_agent_sdk import ClaudeAgentOptions, query
        from claude_agent_sdk.types import AssistantMessage, TextBlock

        # Build the prompt from the last user message
        last_user_msg = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                last_user_msg = msg.get("content", "")
                break

        if not last_user_msg:
            return

        try:
            options = ClaudeAgentOptions(
                system_prompt=system,
                max_turns=1,
            )
            async for message in query(prompt=last_user_msg, options=options):
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            yield block.text
        except Exception as exc:
            raise ProviderError(f"Claude Code SDK error: {exc}") from exc


def get_provider(provider_name: str, base_url: str | None = None) -> Provider:
    """Return a Provider instance for the given provider name.

    Args:
        provider_name: One of ``"anthropic"``, ``"openai"``, or
            ``"openai-compatible"``.
        base_url: Optional base URL override for OpenAI-compatible providers.
            Ignored for ``"anthropic"``.

    Returns:
        A ready-to-use :class:`Provider` instance.

    Raises:
        ProviderError: If ``provider_name`` is not recognised.
    """
    if provider_name == "anthropic":
        return AnthropicProvider()

    if provider_name in ("openai", "openai-compatible"):
        effective_base_url = base_url if base_url else _OPENAI_DEFAULT_BASE_URL
        return OpenAIProvider(base_url=effective_base_url)

    if provider_name == "claude-code":
        return ClaudeCodeProvider()

    raise ProviderError(
        f"Unknown provider: {provider_name!r}. Supported: 'anthropic', 'openai', 'openai-compatible', 'claude-code'."
    )


def get_provider_for_agent(
    agent_class: str,
    model_provider: str,
    base_url: str | None = None,
) -> Provider:
    """Return the appropriate provider based on agent class (DEC-026).

    For subscription agents, routes through ClaudeCodeProvider (uses
    the user's subscription). For automation agents, uses the standard
    API provider based on model_provider setting.

    Args:
        agent_class: "automation" or "subscription"
        model_provider: Provider name from agent config (e.g., "anthropic")
        base_url: Optional base URL for OpenAI-compatible providers

    Returns:
        A Provider instance appropriate for the agent class.
    """
    if agent_class == "subscription":
        return ClaudeCodeProvider()
    return get_provider(model_provider, base_url)

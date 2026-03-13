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
import os
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any

import anthropic
import httpx

logger = logging.getLogger(__name__)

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
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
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
        api_key = os.environ.get("OPENAI_API_KEY", "")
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
# Registry
# ---------------------------------------------------------------------------

_REGISTRY: dict[str, type[Provider]] = {
    "anthropic": AnthropicProvider,
}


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

    raise ProviderError(
        f"Unknown provider: {provider_name!r}. Supported values are: 'anthropic', 'openai', 'openai-compatible'."
    )

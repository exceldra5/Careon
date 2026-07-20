"""Embedding providers for local CareON retrieval experiments."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlparse

import httpx

from careon.rag.pipeline import EmbeddingProvider, HashingEmbeddingProvider


class EmbeddingProviderError(RuntimeError):
    """Base error for embedding provider failures."""


class EmbeddingProviderUnavailable(EmbeddingProviderError):
    """Raised when the configured provider cannot be reached."""


class EmbeddingResponseInvalid(EmbeddingProviderError):
    """Raised when a provider returns an unusable vector."""


@dataclass(frozen=True)
class OllamaEmbeddingSettings:
    model: str = "qwen3-embedding:0.6b"
    base_url: str = "http://127.0.0.1:11434"
    dimensions: int | None = None
    timeout_seconds: float = 60.0
    allow_remote: bool = False

    def __post_init__(self) -> None:
        if not self.model.strip():
            raise ValueError("embedding model must not be blank")
        if self.dimensions is not None and self.dimensions < 1:
            raise ValueError("embedding dimensions must be positive")
        if self.timeout_seconds <= 0:
            raise ValueError("embedding timeout must be positive")
        parsed = urlparse(self.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("embedding base URL must be HTTP or HTTPS")
        loopback_hosts = {"127.0.0.1", "localhost", "::1"}
        if not self.allow_remote and parsed.hostname not in loopback_hosts:
            raise ValueError("remote embedding endpoint requires explicit opt-in")


class EmbeddingJsonTransport(Protocol):
    def post_json(
        self,
        url: str,
        *,
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]: ...


class HttpxEmbeddingTransport:
    def post_json(
        self,
        url: str,
        *,
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        try:
            response = httpx.post(url, json=payload, timeout=timeout_seconds)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, json.JSONDecodeError) as error:
            raise EmbeddingProviderUnavailable("embedding provider request failed") from error
        if not isinstance(data, dict):
            raise EmbeddingResponseInvalid("embedding provider returned a non-object response")
        return data


class OllamaEmbeddingProvider:
    """Call Ollama's local POST /api/embed endpoint without automatic fallback."""

    def __init__(
        self,
        settings: OllamaEmbeddingSettings,
        transport: EmbeddingJsonTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport or HttpxEmbeddingTransport()
        dimensions = settings.dimensions if settings.dimensions is not None else "native"
        self.model = f"ollama/{settings.model}:{dimensions}"

    def embed(self, text: str) -> tuple[float, ...]:
        if not text.strip():
            raise ValueError("embedding input must not be blank")
        payload: dict[str, Any] = {
            "model": self._settings.model,
            "input": text,
            "truncate": False,
        }
        if self._settings.dimensions is not None:
            payload["dimensions"] = self._settings.dimensions
        response = self._transport.post_json(
            f"{self._settings.base_url.rstrip('/')}/api/embed",
            payload=payload,
            timeout_seconds=self._settings.timeout_seconds,
        )
        return self._parse_vector(response)

    def _parse_vector(self, response: dict[str, Any]) -> tuple[float, ...]:
        raw_embeddings = response.get("embeddings")
        if not isinstance(raw_embeddings, list) or len(raw_embeddings) != 1:
            raise EmbeddingResponseInvalid("embedding response must contain exactly one vector")
        raw_vector = raw_embeddings[0]
        if not isinstance(raw_vector, list) or not raw_vector:
            raise EmbeddingResponseInvalid("embedding vector must not be empty")
        if self._settings.dimensions is not None and len(raw_vector) != self._settings.dimensions:
            raise EmbeddingResponseInvalid("embedding vector dimension does not match request")

        vector: list[float] = []
        for raw_value in raw_vector:
            if isinstance(raw_value, bool) or not isinstance(raw_value, int | float):
                raise EmbeddingResponseInvalid("embedding vector must contain numbers")
            value = float(raw_value)
            if not math.isfinite(value):
                raise EmbeddingResponseInvalid("embedding vector must contain finite values")
            vector.append(value)
        return tuple(vector)


def create_embedding_provider(
    provider: str,
    *,
    dimensions: int,
    model: str = "qwen3-embedding:0.6b",
    base_url: str = "http://127.0.0.1:11434",
    timeout_seconds: float = 60.0,
) -> EmbeddingProvider:
    """Create an explicit local ablation embedding provider without fallback."""
    if provider == "hashing":
        return HashingEmbeddingProvider(dimensions=dimensions)
    if provider == "ollama":
        return OllamaEmbeddingProvider(
            OllamaEmbeddingSettings(
                model=model,
                base_url=base_url,
                dimensions=dimensions,
                timeout_seconds=timeout_seconds,
            )
        )
    raise ValueError(f"unsupported embedding provider: {provider}")


__all__ = [
    "EmbeddingProviderUnavailable",
    "EmbeddingResponseInvalid",
    "HttpxEmbeddingTransport",
    "OllamaEmbeddingProvider",
    "OllamaEmbeddingSettings",
    "create_embedding_provider",
]

from __future__ import annotations

import math
import unittest
from typing import Any

from careon.rag.providers import (
    EmbeddingProviderUnavailable,
    EmbeddingResponseInvalid,
    OllamaEmbeddingProvider,
    OllamaEmbeddingSettings,
)


class FakeEmbeddingTransport:
    def __init__(self, response: dict[str, Any] | None = None) -> None:
        self.response = response or {
            "model": "qwen3-embedding:0.6b",
            "embeddings": [[0.25, -0.5, 0.75]],
        }
        self.calls: list[dict[str, Any]] = []

    def post_json(
        self,
        url: str,
        *,
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "url": url,
                "payload": payload,
                "timeout_seconds": timeout_seconds,
            }
        )
        return self.response


class UnavailableEmbeddingTransport(FakeEmbeddingTransport):
    def post_json(
        self,
        url: str,
        *,
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        del url, payload, timeout_seconds
        raise EmbeddingProviderUnavailable("fixture unavailable")


class OllamaEmbeddingProviderTests(unittest.TestCase):
    def test_provider_uses_official_embed_contract_without_truncation(self) -> None:
        transport = FakeEmbeddingTransport()
        provider = OllamaEmbeddingProvider(
            OllamaEmbeddingSettings(
                model="qwen3-embedding:0.6b",
                base_url="http://127.0.0.1:11434/",
                dimensions=3,
                timeout_seconds=12.5,
            ),
            transport,
        )

        vector = provider.embed("외래 치료 중 발열 재발")

        self.assertEqual((0.25, -0.5, 0.75), vector)
        self.assertEqual("ollama/qwen3-embedding:0.6b:3", provider.model)
        self.assertEqual(
            {
                "url": "http://127.0.0.1:11434/api/embed",
                "payload": {
                    "model": "qwen3-embedding:0.6b",
                    "input": "외래 치료 중 발열 재발",
                    "truncate": False,
                    "dimensions": 3,
                },
                "timeout_seconds": 12.5,
            },
            transport.calls[0],
        )

    def test_provider_rejects_blank_input_before_transport_call(self) -> None:
        transport = FakeEmbeddingTransport()
        provider = OllamaEmbeddingProvider(OllamaEmbeddingSettings(), transport)

        with self.assertRaisesRegex(ValueError, "blank"):
            provider.embed("   ")

        self.assertEqual([], transport.calls)

    def test_provider_rejects_wrong_dimension_or_non_finite_vector(self) -> None:
        cases = (
            {"embeddings": [[0.1, 0.2]]},
            {"embeddings": [[0.1, math.nan, 0.3]]},
            {"embeddings": []},
        )
        for response in cases:
            with self.subTest(response=response):
                provider = OllamaEmbeddingProvider(
                    OllamaEmbeddingSettings(dimensions=3),
                    FakeEmbeddingTransport(response),
                )

                with self.assertRaises(EmbeddingResponseInvalid):
                    provider.embed("fixture")

    def test_provider_does_not_fallback_when_ollama_is_unavailable(self) -> None:
        provider = OllamaEmbeddingProvider(
            OllamaEmbeddingSettings(),
            UnavailableEmbeddingTransport(),
        )

        with self.assertRaises(EmbeddingProviderUnavailable):
            provider.embed("fixture")


if __name__ == "__main__":
    unittest.main()

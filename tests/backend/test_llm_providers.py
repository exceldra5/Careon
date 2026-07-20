from __future__ import annotations

import json
import unittest
from typing import Any
from uuid import uuid4

from pydantic import BaseModel

from careon.llm.providers import (
    FakeStructuredProvider,
    ProviderConfigurationError,
    ProviderFactory,
    ProviderMode,
    ProviderSettings,
    ProviderUnavailable,
    StructuredOutputInvalid,
    StructuredRequest,
)


class FixtureObservation(BaseModel):
    signal: str


class RecordingTransport:
    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self.responses = responses
        self.calls: list[dict[str, Any]] = []

    def post_json(
        self,
        url: str,
        *,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "url": url,
                "headers": headers,
                "payload": payload,
                "timeout_seconds": timeout_seconds,
            }
        )
        return self.responses.pop(0)


def _request(fixture_key: str = "fixture-ok") -> StructuredRequest:
    return StructuredRequest(
        trace_id=uuid4(),
        synthetic=True,
        input_text="synthetic fixture input",
        fixture_key=fixture_key,
    )


class StructuredProviderTests(unittest.TestCase):
    def test_request_rejects_non_synthetic_input(self) -> None:
        with self.assertRaisesRegex(ValueError, "synthetic"):
            StructuredRequest(
                trace_id=uuid4(),
                synthetic=False,
                input_text="fixture input",
                fixture_key="fixture",
            )

    def test_request_repr_hides_input_text(self) -> None:
        request = _request()

        self.assertNotIn("synthetic fixture input", repr(request))

    def test_fake_provider_returns_schema_validated_fixture(self) -> None:
        provider = FakeStructuredProvider({"fixture-ok": [{"signal": "alpha"}]})

        result = provider.generate(_request(), FixtureObservation)

        self.assertEqual(FixtureObservation(signal="alpha"), result)
        self.assertEqual(1, provider.call_count)

    def test_missing_fake_fixture_fails_without_network_fallback(self) -> None:
        provider = ProviderFactory.create(
            ProviderSettings(),
            fixtures={"another-fixture": [{"signal": "unused"}]},
        )

        with self.assertRaises(ProviderUnavailable):
            provider.generate(_request("missing-fixture"), FixtureObservation)

    def test_invalid_output_retries_once_then_succeeds(self) -> None:
        provider = FakeStructuredProvider(
            {"fixture-retry": [{"wrong": "shape"}, {"signal": "recovered"}]}
        )

        result = provider.generate(_request("fixture-retry"), FixtureObservation)

        self.assertEqual("recovered", result.signal)
        self.assertEqual(2, provider.call_count)

    def test_two_invalid_outputs_raise_without_unbounded_retry(self) -> None:
        provider = FakeStructuredProvider(
            {"fixture-invalid": [{"wrong": 1}, {"wrong": 2}, {"signal": "too-late"}]}
        )

        with self.assertRaises(StructuredOutputInvalid):
            provider.generate(_request("fixture-invalid"), FixtureObservation)

        self.assertEqual(2, provider.call_count)

    def test_external_provider_requires_explicit_enable_and_key(self) -> None:
        disabled = ProviderSettings(
            mode=ProviderMode.OPENAI_COMPATIBLE,
            model="fixture-model",
            external_enabled=False,
            api_key="synthetic-secret-value",
        )
        missing_key = ProviderSettings(
            mode=ProviderMode.OPENAI_COMPATIBLE,
            model="fixture-model",
            external_enabled=True,
        )

        self.assertNotIn("synthetic-secret-value", repr(disabled))
        with self.assertRaises(ProviderConfigurationError):
            ProviderFactory.create(disabled)
        with self.assertRaises(ProviderConfigurationError):
            ProviderFactory.create(missing_key)

    def test_ollama_request_uses_schema_and_zero_temperature(self) -> None:
        transport = RecordingTransport(
            [{"message": {"content": json.dumps({"signal": "ollama-fixture"})}}]
        )
        settings = ProviderSettings(
            mode=ProviderMode.OLLAMA,
            model="fixture-model",
            base_url="http://127.0.0.1:11434",
        )
        provider = ProviderFactory.create(settings, transport=transport)

        result = provider.generate(_request(), FixtureObservation)

        self.assertEqual("ollama-fixture", result.signal)
        call = transport.calls[0]
        self.assertEqual("http://127.0.0.1:11434/api/chat", call["url"])
        self.assertEqual(0, call["payload"]["options"]["temperature"])
        self.assertFalse(call["payload"]["think"])
        self.assertEqual(FixtureObservation.model_json_schema(), call["payload"]["format"])

    def test_ollama_invalid_payload_stops_after_one_retry(self) -> None:
        transport = RecordingTransport([{"invalid": True}, {"invalid": True}])
        provider = ProviderFactory.create(
            ProviderSettings(mode=ProviderMode.OLLAMA, model="fixture-model"),
            transport=transport,
        )

        with self.assertRaises(StructuredOutputInvalid):
            provider.generate(_request(), FixtureObservation)

        self.assertEqual(2, len(transport.calls))

    def test_openai_compatible_provider_requires_and_uses_explicit_key(self) -> None:
        transport = RecordingTransport(
            [{"choices": [{"message": {"content": json.dumps({"signal": "external-fixture"})}}]}]
        )
        settings = ProviderSettings(
            mode=ProviderMode.OPENAI_COMPATIBLE,
            model="fixture-model",
            base_url="https://example.invalid/v1",
            external_enabled=True,
            api_key="synthetic-key-for-test",
        )
        provider = ProviderFactory.create(settings, transport=transport)

        result = provider.generate(_request(), FixtureObservation)

        self.assertEqual("external-fixture", result.signal)
        call = transport.calls[0]
        self.assertEqual("https://example.invalid/v1/chat/completions", call["url"])
        self.assertEqual("Bearer synthetic-key-for-test", call["headers"]["Authorization"])
        self.assertEqual(0, call["payload"]["temperature"])


if __name__ == "__main__":
    unittest.main()

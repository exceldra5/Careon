"""Fake-first structured-output providers with no automatic external fallback."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol, TypeVar
from uuid import UUID

import httpx
from pydantic import BaseModel, ValidationError

OutputModel = TypeVar("OutputModel", bound=BaseModel)


class ProviderError(RuntimeError):
    pass


class ProviderConfigurationError(ProviderError):
    pass


class ProviderUnavailable(ProviderError):
    pass


class StructuredOutputInvalid(ProviderError):
    pass


class ProviderMode(StrEnum):
    FAKE = "fake"
    OLLAMA = "ollama"
    OPENAI_COMPATIBLE = "openai_compatible"


@dataclass(frozen=True)
class StructuredRequest:
    trace_id: UUID
    synthetic: bool
    input_text: str = field(repr=False)
    fixture_key: str | None = None
    system_prompt: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if not self.synthetic:
            raise ValueError("LLM scaffold accepts synthetic input only")
        if not self.input_text.strip():
            raise ValueError("input_text must not be blank")
        if self.system_prompt is not None and not self.system_prompt.strip():
            raise ValueError("system_prompt must not be blank")


@dataclass(frozen=True)
class ProviderSettings:
    mode: ProviderMode = ProviderMode.FAKE
    model: str = "fixture-model"
    base_url: str = "http://127.0.0.1:11434"
    external_enabled: bool = False
    api_key: str | None = field(default=None, repr=False)
    timeout_seconds: float = 30.0


class JsonTransport(Protocol):
    def post_json(
        self,
        url: str,
        *,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]: ...


class HttpxJsonTransport:
    def post_json(
        self,
        url: str,
        *,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        try:
            response = httpx.post(
                url,
                headers=headers,
                json=payload,
                timeout=timeout_seconds,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, json.JSONDecodeError) as error:
            raise ProviderUnavailable("structured provider request failed") from error
        if not isinstance(data, dict):
            raise ProviderUnavailable("structured provider returned a non-object response")
        return data


class StructuredProvider(ABC):
    max_attempts = 2

    def generate(
        self,
        request: StructuredRequest,
        output_model: type[OutputModel],
    ) -> OutputModel:
        last_error: Exception | None = None
        for _ in range(self.max_attempts):
            try:
                raw_output = self._generate_payload(request, output_model)
                return output_model.model_validate(raw_output)
            except (ValidationError, StructuredOutputInvalid) as error:
                last_error = error
        raise StructuredOutputInvalid(
            "provider output failed schema validation twice"
        ) from last_error

    @abstractmethod
    def _generate_payload(
        self,
        request: StructuredRequest,
        output_model: type[BaseModel],
    ) -> Any:
        raise NotImplementedError


class FakeStructuredProvider(StructuredProvider):
    def __init__(self, fixtures: Mapping[str, Sequence[dict[str, Any]]]) -> None:
        self._fixtures = {key: list(values) for key, values in fixtures.items()}
        self.call_count = 0

    def _generate_payload(
        self,
        request: StructuredRequest,
        output_model: type[BaseModel],
    ) -> Any:
        del output_model
        self.call_count += 1
        fixture_key = request.fixture_key
        if fixture_key is None or not self._fixtures.get(fixture_key):
            raise ProviderUnavailable("no deterministic fixture is configured")
        return self._fixtures[fixture_key].pop(0)


class OllamaStructuredProvider(StructuredProvider):
    def __init__(self, settings: ProviderSettings, transport: JsonTransport) -> None:
        self._settings = settings
        self._transport = transport

    def _generate_payload(
        self,
        request: StructuredRequest,
        output_model: type[BaseModel],
    ) -> Any:
        messages = []
        if request.system_prompt is not None:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.input_text})
        response = self._transport.post_json(
            f"{self._settings.base_url.rstrip('/')}/api/chat",
            headers={"Content-Type": "application/json"},
            payload={
                "model": self._settings.model,
                "messages": messages,
                "format": output_model.model_json_schema(),
                "stream": False,
                "think": False,
                "options": {"temperature": 0},
            },
            timeout_seconds=self._settings.timeout_seconds,
        )
        try:
            content = response["message"]["content"]
            return json.loads(content) if isinstance(content, str) else content
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise StructuredOutputInvalid("Ollama response did not contain valid JSON") from error


class OpenAICompatibleStructuredProvider(StructuredProvider):
    def __init__(self, settings: ProviderSettings, transport: JsonTransport) -> None:
        self._settings = settings
        self._transport = transport

    def _generate_payload(
        self,
        request: StructuredRequest,
        output_model: type[BaseModel],
    ) -> Any:
        messages = []
        if request.system_prompt is not None:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.input_text})
        response = self._transport.post_json(
            f"{self._settings.base_url.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {self._settings.api_key}",
                "Content-Type": "application/json",
            },
            payload={
                "model": self._settings.model,
                "messages": messages,
                "temperature": 0,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": output_model.__name__,
                        "strict": True,
                        "schema": output_model.model_json_schema(),
                    },
                },
            },
            timeout_seconds=self._settings.timeout_seconds,
        )
        try:
            content = response["choices"][0]["message"]["content"]
            return json.loads(content) if isinstance(content, str) else content
        except (IndexError, KeyError, TypeError, json.JSONDecodeError) as error:
            raise StructuredOutputInvalid(
                "OpenAI-compatible response did not contain valid JSON"
            ) from error


class ProviderFactory:
    @staticmethod
    def create(
        settings: ProviderSettings,
        *,
        transport: JsonTransport | None = None,
        fixtures: Mapping[str, Sequence[dict[str, Any]]] | None = None,
    ) -> StructuredProvider:
        if settings.mode == ProviderMode.FAKE:
            return FakeStructuredProvider(fixtures or {})

        active_transport = transport or HttpxJsonTransport()
        if settings.mode == ProviderMode.OLLAMA:
            return OllamaStructuredProvider(settings, active_transport)

        if settings.mode == ProviderMode.OPENAI_COMPATIBLE:
            if not settings.external_enabled:
                raise ProviderConfigurationError("external provider is not explicitly enabled")
            if not settings.api_key:
                raise ProviderConfigurationError("external provider requires an API key")
            return OpenAICompatibleStructuredProvider(settings, active_transport)

        raise ProviderConfigurationError("unsupported provider mode")

"""Environment configuration with fail-closed clinical defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import StrEnum


class RuntimeEnvironment(StrEnum):
    LOCAL = "local"
    TEST = "test"


def _parse_boolean(name: str, value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean value")


@dataclass(frozen=True)
class AppSettings:
    environment: RuntimeEnvironment
    database_url: str
    external_llm_enabled: bool
    external_llm_api_key: str | None = field(default=None, repr=False)
    clinical_readiness: str = field(default="configuration_blocked", init=False)

    @classmethod
    def from_environment(cls) -> AppSettings:
        environment_value = os.getenv("CAREON_ENVIRONMENT", RuntimeEnvironment.LOCAL.value)
        try:
            environment = RuntimeEnvironment(environment_value)
        except ValueError as error:
            allowed = ", ".join(item.value for item in RuntimeEnvironment)
            raise ValueError(f"CAREON_ENVIRONMENT must be one of: {allowed}") from error

        enabled = _parse_boolean(
            "CAREON_EXTERNAL_LLM_ENABLED",
            os.getenv("CAREON_EXTERNAL_LLM_ENABLED", "false"),
        )
        api_key = os.getenv("CAREON_EXTERNAL_LLM_API_KEY") or None

        return cls(
            environment=environment,
            database_url=os.getenv("CAREON_DATABASE_URL", "sqlite:///./careon.db"),
            external_llm_enabled=enabled,
            external_llm_api_key=api_key,
        )

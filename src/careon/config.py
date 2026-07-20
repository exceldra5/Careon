"""Environment configuration with fail-closed clinical defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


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


def _parse_positive_integer(name: str, value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as error:
        raise ValueError(f"{name} must be a positive integer") from error
    if parsed < 1:
        raise ValueError(f"{name} must be a positive integer")
    return parsed


@dataclass(frozen=True)
class AppSettings:
    environment: RuntimeEnvironment
    database_url: str
    external_llm_enabled: bool
    external_llm_api_key: str | None = field(default=None, repr=False)
    ablation_inspector_enabled: bool = False
    ablation_demo_enabled: bool = False
    ablation_vector_database: Path = Path(
        "data/vector-db/local-ablation/multi-pghd-v0.1.sqlite3"
    )
    ablation_vector_index_id: str = "CAREON_MULTI_PGHD_V01_ABLATION"
    ablation_vector_index_version: str = "multi-pghd-v0.1-ablation"
    ablation_embedding_provider: str = "ollama"
    ablation_embedding_dimensions: int = 384
    ablation_embedding_model: str = "qwen3-embedding:0.6b"
    ablation_embedding_base_url: str = "http://127.0.0.1:11434"
    ablation_llm_model: str = "qwen3.5:4b"
    ablation_llm_base_url: str = "http://127.0.0.1:11434"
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
        inspector_enabled = _parse_boolean(
            "CAREON_ABLATION_INSPECTOR_ENABLED",
            os.getenv("CAREON_ABLATION_INSPECTOR_ENABLED", "false"),
        )
        demo_enabled = _parse_boolean(
            "CAREON_ABLATION_DEMO_ENABLED",
            os.getenv("CAREON_ABLATION_DEMO_ENABLED", "false"),
        )
        embedding_provider = os.getenv("CAREON_ABLATION_EMBEDDING_PROVIDER", "ollama")
        if embedding_provider not in {"hashing", "ollama"}:
            raise ValueError("CAREON_ABLATION_EMBEDDING_PROVIDER must be hashing or ollama")
        embedding_dimensions = _parse_positive_integer(
            "CAREON_ABLATION_EMBEDDING_DIMENSIONS",
            os.getenv("CAREON_ABLATION_EMBEDDING_DIMENSIONS", "384"),
        )

        return cls(
            environment=environment,
            database_url=os.getenv("CAREON_DATABASE_URL", "sqlite:///./careon.db"),
            external_llm_enabled=enabled,
            external_llm_api_key=api_key,
            ablation_inspector_enabled=inspector_enabled,
            ablation_demo_enabled=demo_enabled,
            ablation_vector_database=Path(
                os.getenv(
                    "CAREON_ABLATION_VECTOR_DATABASE",
                    "data/vector-db/local-ablation/multi-pghd-v0.1.sqlite3",
                )
            ),
            ablation_vector_index_id=os.getenv(
                "CAREON_ABLATION_VECTOR_INDEX_ID",
                "CAREON_MULTI_PGHD_V01_ABLATION",
            ),
            ablation_vector_index_version=os.getenv(
                "CAREON_ABLATION_VECTOR_INDEX_VERSION",
                "multi-pghd-v0.1-ablation",
            ),
            ablation_embedding_provider=embedding_provider,
            ablation_embedding_dimensions=embedding_dimensions,
            ablation_embedding_model=os.getenv(
                "CAREON_ABLATION_EMBEDDING_MODEL",
                "qwen3-embedding:0.6b",
            ),
            ablation_embedding_base_url=os.getenv(
                "CAREON_ABLATION_EMBEDDING_BASE_URL",
                "http://127.0.0.1:11434",
            ),
            ablation_llm_model=os.getenv(
                "CAREON_ABLATION_LLM_MODEL",
                "qwen3.5:4b",
            ),
            ablation_llm_base_url=os.getenv(
                "CAREON_ABLATION_LLM_BASE_URL",
                "http://127.0.0.1:11434",
            ),
        )

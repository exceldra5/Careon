"""Public contracts for the local ablation Vector DB inspector."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from careon.api.contracts import StrictContract


class VectorIndexSummaryContract(StrictContract):
    execution_mode: Literal["ablation"]
    index_id: str
    version: str
    manifest_version: str
    embedding_model: str
    status: Literal["candidate"]
    chunk_count: int = Field(ge=0)
    document_count: int = Field(ge=0)
    dimensions: int = Field(gt=0)


class VectorChunkContract(StrictContract):
    chunk_id: str
    document_id: str
    document_version: str
    document_title: str
    locator: str
    source_status: str
    clinical_domain: str
    applicable_rule_ids: list[str]
    review_status: str
    text_preview: str
    character_count: int = Field(ge=0)
    dimensions: int = Field(gt=0)


class VectorChunkListContract(StrictContract):
    execution_mode: Literal["ablation"]
    chunks: list[VectorChunkContract]


class VectorSearchRequest(StrictContract):
    synthetic: Literal[True]
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=20)
    min_score: float = Field(default=0.1, ge=0.0, le=1.0)

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("query must not be blank")
        return value


class VectorSearchMatchContract(StrictContract):
    chunk_id: str
    document_id: str
    document_version: str
    document_title: str
    locator: str
    clinical_domain: str
    applicable_rule_ids: list[str]
    review_status: str
    text_preview: str
    score: float = Field(ge=-1.0, le=1.0)


class VectorSearchResponseContract(StrictContract):
    execution_mode: Literal["ablation"]
    status: Literal["grounded", "no_evidence", "configuration_blocked"]
    query: str
    matches: list[VectorSearchMatchContract]
    blockers: list[str]


__all__ = [
    "VectorChunkContract",
    "VectorChunkListContract",
    "VectorIndexSummaryContract",
    "VectorSearchMatchContract",
    "VectorSearchRequest",
    "VectorSearchResponseContract",
]

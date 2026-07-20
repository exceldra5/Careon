"""Read-only, human-readable views over an ablation vector index."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from careon.rag.pipeline import (
    AblationRagPipeline,
    EmbeddingProvider,
    ExecutionMode,
    IndexStatus,
    SqliteVectorStore,
)


class VectorInspectorUnavailable(RuntimeError):
    """Raised when the local ablation index cannot be inspected safely."""


@dataclass(frozen=True)
class VectorIndexSummary:
    execution_mode: str
    index_id: str
    version: str
    manifest_version: str
    embedding_model: str
    status: str
    chunk_count: int
    document_count: int
    dimensions: int


@dataclass(frozen=True)
class VectorChunkView:
    chunk_id: str
    document_id: str
    document_version: str
    document_title: str
    locator: str
    source_status: str
    clinical_domain: str
    applicable_rule_ids: tuple[str, ...]
    review_status: str
    text_preview: str
    character_count: int
    dimensions: int


@dataclass(frozen=True)
class VectorSearchMatchView:
    chunk_id: str
    document_id: str
    document_version: str
    document_title: str
    locator: str
    clinical_domain: str
    applicable_rule_ids: tuple[str, ...]
    review_status: str
    text_preview: str
    score: float


@dataclass(frozen=True)
class VectorSearchView:
    execution_mode: str
    status: str
    query: str
    matches: tuple[VectorSearchMatchView, ...]
    blockers: tuple[str, ...]


class AblationVectorInspector:
    """Inspect one candidate index without exposing or activating raw vectors."""

    def __init__(
        self,
        database_path: Path,
        index_id: str,
        embedding: EmbeddingProvider,
        *,
        preview_characters: int = 280,
        expected_version: str | None = None,
    ) -> None:
        if preview_characters < 1:
            raise ValueError("preview_characters must be positive")
        self._database_path = database_path
        self._index_id = index_id
        self._embedding = embedding
        self._preview_characters = preview_characters
        self._expected_version = expected_version

    def summary(self) -> VectorIndexSummary:
        store = self._open_store()
        try:
            index = self._validated_index(store)
            chunks = store.chunks(self._index_id)
            dimensions = {len(item.vector) for item in chunks}
            if not chunks or len(dimensions) != 1 or dimensions == {0}:
                raise VectorInspectorUnavailable("ablation index vectors are invalid")
            return VectorIndexSummary(
                execution_mode=ExecutionMode.ABLATION.value,
                index_id=str(index["index_id"]),
                version=str(index["version"]),
                manifest_version=str(index["manifest_version"]),
                embedding_model=str(index["embedding_model"]),
                status=str(index["status"]),
                chunk_count=len(chunks),
                document_count=len({item.chunk.document_id for item in chunks}),
                dimensions=next(iter(dimensions)),
            )
        except sqlite3.Error as error:
            raise VectorInspectorUnavailable("vector database could not be read") from error
        finally:
            store.close()

    def list_chunks(
        self,
        *,
        clinical_domain: str | None = None,
        document_id: str | None = None,
        locator: str | None = None,
        rule_id: str | None = None,
    ) -> tuple[VectorChunkView, ...]:
        store = self._open_store()
        try:
            self._validated_index(store)
            chunks = sorted(
                store.chunks(self._index_id),
                key=lambda item: (
                    item.chunk.document_id,
                    item.chunk.locator,
                    item.chunk.chunk_id,
                ),
            )
            views = tuple(
                VectorChunkView(
                    chunk_id=item.chunk.chunk_id,
                    document_id=item.chunk.document_id,
                    document_version=item.chunk.document_version,
                    document_title=item.chunk.document_title,
                    locator=item.chunk.locator,
                    source_status=item.chunk.source_status.value,
                    clinical_domain=item.chunk.clinical_domain,
                    applicable_rule_ids=item.chunk.applicable_rule_ids,
                    review_status=item.chunk.review_status,
                    text_preview=self._preview(item.chunk.text),
                    character_count=len(item.chunk.text),
                    dimensions=len(item.vector),
                )
                for item in chunks
            )
            return tuple(
                item
                for item in views
                if (clinical_domain is None or item.clinical_domain == clinical_domain)
                and (document_id is None or item.document_id == document_id)
                and (locator is None or item.locator == locator)
                and (rule_id is None or rule_id in item.applicable_rule_ids)
            )
        except sqlite3.Error as error:
            raise VectorInspectorUnavailable("vector database could not be read") from error
        finally:
            store.close()

    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.1,
        applicable_rule_ids: tuple[str, ...] = (),
    ) -> VectorSearchView:
        normalized_query = query.strip()
        if not normalized_query:
            raise ValueError("query must not be blank")
        store = self._open_store()
        try:
            self._validated_index(store)
            candidate_top_k = (
                max(top_k, len(store.chunks(self._index_id))) if applicable_rule_ids else top_k
            )
            result = AblationRagPipeline(store, self._embedding).retrieve_candidate(
                self._index_id,
                normalized_query,
                top_k=candidate_top_k,
                min_score=min_score,
            )
            required_rules = set(applicable_rule_ids)
            matches = tuple(
                match
                for match in result.matches
                if not required_rules
                or (
                    match.chunk.review_status == "approved"
                    and required_rules.intersection(match.chunk.applicable_rule_ids)
                )
            )[:top_k]
            return VectorSearchView(
                execution_mode=result.execution_mode.value,
                status=("grounded" if matches else "no_evidence"),
                query=normalized_query,
                matches=tuple(
                    VectorSearchMatchView(
                        chunk_id=match.chunk.chunk_id,
                        document_id=match.chunk.document_id,
                        document_version=match.chunk.document_version,
                        document_title=match.chunk.document_title,
                        locator=match.chunk.locator,
                        clinical_domain=match.chunk.clinical_domain,
                        applicable_rule_ids=match.chunk.applicable_rule_ids,
                        review_status=match.chunk.review_status,
                        text_preview=self._preview(match.chunk.text),
                        score=match.score,
                    )
                    for match in matches
                ),
                blockers=(
                    result.blockers
                    if matches or not required_rules
                    else (*result.blockers, "no_rule_linked_evidence")
                ),
            )
        except sqlite3.Error as error:
            raise VectorInspectorUnavailable("vector database could not be read") from error
        finally:
            store.close()

    def _open_store(self) -> SqliteVectorStore:
        if not self._database_path.is_file():
            raise VectorInspectorUnavailable(
                f"vector database does not exist: {self._database_path}"
            )
        try:
            return SqliteVectorStore(self._database_path, read_only=True)
        except (OSError, sqlite3.Error) as error:
            raise VectorInspectorUnavailable("vector database could not be opened") from error

    def _validated_index(self, store: SqliteVectorStore) -> sqlite3.Row:
        try:
            index = store.index_record(self._index_id)
        except sqlite3.Error as error:
            raise VectorInspectorUnavailable("vector database schema is unavailable") from error
        if index is None:
            raise VectorInspectorUnavailable("ablation index does not exist")
        if self._expected_version is not None and str(index["version"]) != self._expected_version:
            raise VectorInspectorUnavailable(
                "ablation index version mismatch: "
                f"expected {self._expected_version}, found {index['version']}"
            )
        if index["status"] != IndexStatus.CANDIDATE.value:
            raise VectorInspectorUnavailable("inspector only supports a candidate ablation index")
        if not str(index["version"]).endswith("-ablation") or not str(
            index["manifest_version"]
        ).endswith("-ablation"):
            raise VectorInspectorUnavailable("index is not marked for ablation")
        if index["embedding_model"] != self._embedding.model:
            raise VectorInspectorUnavailable("embedding model does not match the ablation index")
        return index

    def _preview(self, text: str) -> str:
        if len(text) <= self._preview_characters:
            return text
        return f"{text[: self._preview_characters].rstrip()}…"


__all__ = [
    "AblationVectorInspector",
    "VectorChunkView",
    "VectorIndexSummary",
    "VectorInspectorUnavailable",
    "VectorSearchMatchView",
    "VectorSearchView",
]

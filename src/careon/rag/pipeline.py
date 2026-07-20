"""Small-corpus RAG foundation with explicit candidate and active states."""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Protocol


class EvidenceStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    RETIRED = "retired"


class IndexStatus(StrEnum):
    CANDIDATE = "candidate"
    ACTIVE = "active"


class RetrievalStatus(StrEnum):
    GROUNDED = "grounded"
    NO_EVIDENCE = "no_evidence"
    CONFIGURATION_BLOCKED = "configuration_blocked"


class ExecutionMode(StrEnum):
    PRODUCT = "product"
    ABLATION = "ablation"


@dataclass(frozen=True)
class EvidenceDocument:
    document_id: str
    version: str
    title: str
    sha256: str
    status: EvidenceStatus


@dataclass(frozen=True)
class SourceSection:
    locator: str
    text: str
    clinical_domain: str = "unclassified"
    applicable_rule_ids: tuple[str, ...] = ()
    review_status: str = "approved"


@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    document_id: str
    document_version: str
    document_title: str
    document_hash: str
    source_status: EvidenceStatus
    locator: str
    text: str
    content_hash: str
    clinical_domain: str = "unclassified"
    applicable_rule_ids: tuple[str, ...] = ()
    review_status: str = "approved"


@dataclass(frozen=True)
class RagIndexMetadata:
    index_id: str
    version: str
    manifest_version: str
    embedding_model: str


@dataclass(frozen=True)
class IndexApproval:
    reviewer: str
    reviewed_at: date

    def __post_init__(self) -> None:
        if not self.reviewer.strip():
            raise ValueError("index approval requires a reviewer")


@dataclass(frozen=True)
class EmbeddedChunk:
    chunk: EvidenceChunk
    vector: tuple[float, ...]


@dataclass(frozen=True)
class RetrievalMatch:
    chunk: EvidenceChunk
    score: float


@dataclass(frozen=True)
class RetrievalResult:
    status: RetrievalStatus
    matches: tuple[RetrievalMatch, ...] = ()
    blockers: tuple[str, ...] = ()
    execution_mode: ExecutionMode = ExecutionMode.PRODUCT

    @property
    def blocker_codes(self) -> tuple[str, ...]:
        return self.blockers


class ChunkBuilder:
    def build(
        self,
        document: EvidenceDocument,
        sections: tuple[SourceSection, ...],
    ) -> tuple[EvidenceChunk, ...]:
        chunks: list[EvidenceChunk] = []
        for section in sections:
            locator = section.locator.strip()
            content = section.text.strip()
            if not locator or not content:
                raise ValueError("chunk source locator and text must not be blank")
            content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
            identity = "|".join((document.document_id, document.version, locator, content_hash))
            chunk_id = f"CHUNK_{hashlib.sha256(identity.encode('utf-8')).hexdigest()[:24]}"
            chunks.append(
                EvidenceChunk(
                    chunk_id=chunk_id,
                    document_id=document.document_id,
                    document_version=document.version,
                    document_title=document.title,
                    document_hash=document.sha256,
                    source_status=document.status,
                    locator=locator,
                    text=content,
                    content_hash=content_hash,
                    clinical_domain=section.clinical_domain,
                    applicable_rule_ids=section.applicable_rule_ids,
                    review_status=section.review_status,
                )
            )
        return tuple(chunks)


class FakeEmbeddingProvider:
    def __init__(self, model: str, vectors: dict[str, tuple[float, ...]]) -> None:
        self.model = model
        self._vectors = vectors

    def embed(self, text: str) -> tuple[float, ...]:
        try:
            return self._vectors[text]
        except KeyError as error:
            raise ValueError("no deterministic embedding fixture is configured") from error


class HashingEmbeddingProvider:
    """Dependency-free lexical baseline for reproducible local ablations."""

    def __init__(self, dimensions: int = 384) -> None:
        if dimensions < 32:
            raise ValueError("hashing embedding dimensions must be at least 32")
        self.dimensions = dimensions
        self.model = f"careon-hashing-chargram-v1:{dimensions}"

    def embed(self, text: str) -> tuple[float, ...]:
        features = self._features(text)
        if not features:
            return (0.0,) * self.dimensions
        values = [0.0] * self.dimensions
        for feature, count in Counter(features).items():
            digest = hashlib.sha256(feature.encode("utf-8")).digest()
            index = int.from_bytes(digest[:8], "big") % self.dimensions
            sign = 1.0 if digest[8] & 1 else -1.0
            values[index] += sign * (1.0 + math.log(count))
        norm = math.sqrt(sum(value * value for value in values))
        if norm == 0:
            return tuple(values)
        return tuple(value / norm for value in values)

    @staticmethod
    def _features(text: str) -> tuple[str, ...]:
        tokens = re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)
        features: list[str] = []
        for token in tokens:
            features.append(f"word:{token}")
            for width in (2, 3, 4):
                if len(token) < width:
                    continue
                features.extend(
                    f"char{width}:{token[index : index + width]}"
                    for index in range(len(token) - width + 1)
                )
        return tuple(features)


class EmbeddingProvider(Protocol):
    model: str

    def embed(self, text: str) -> tuple[float, ...]: ...


class SqliteVectorStore:
    def __init__(self, database_path: Path, *, read_only: bool = False) -> None:
        if read_only:
            database = f"{database_path.resolve().as_uri()}?mode=ro"
            self._connection = sqlite3.connect(
                database,
                check_same_thread=False,
                uri=True,
            )
        else:
            self._connection = sqlite3.connect(database_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row

    def initialize(self) -> None:
        self._connection.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS rag_indexes (
                index_id TEXT PRIMARY KEY,
                version TEXT NOT NULL,
                manifest_version TEXT NOT NULL,
                embedding_model TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('candidate', 'active')),
                reviewer TEXT,
                reviewed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS rag_chunks (
                index_id TEXT NOT NULL,
                chunk_id TEXT NOT NULL,
                document_id TEXT NOT NULL,
                document_version TEXT NOT NULL,
                document_title TEXT NOT NULL,
                document_hash TEXT NOT NULL,
                source_status TEXT NOT NULL,
                locator TEXT NOT NULL,
                text TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                clinical_domain TEXT NOT NULL DEFAULT 'unclassified',
                applicable_rule_ids_json TEXT NOT NULL DEFAULT '[]',
                review_status TEXT NOT NULL DEFAULT 'approved',
                vector_json TEXT NOT NULL,
                PRIMARY KEY (index_id, chunk_id),
                FOREIGN KEY (index_id) REFERENCES rag_indexes(index_id) ON DELETE CASCADE
            );
            """
        )

    def create_candidate(
        self,
        metadata: RagIndexMetadata,
        embedded_chunks: tuple[EmbeddedChunk, ...],
    ) -> None:
        existing = self._connection.execute(
            "SELECT status FROM rag_indexes WHERE index_id = ?",
            (metadata.index_id,),
        ).fetchone()
        if existing and existing["status"] == IndexStatus.ACTIVE.value:
            raise ValueError("active index cannot be replaced by a candidate")
        with self._connection:
            self._connection.execute(
                "DELETE FROM rag_indexes WHERE index_id = ?",
                (metadata.index_id,),
            )
            self._connection.execute(
                """
                INSERT INTO rag_indexes (
                    index_id, version, manifest_version, embedding_model, status
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    metadata.index_id,
                    metadata.version,
                    metadata.manifest_version,
                    metadata.embedding_model,
                    IndexStatus.CANDIDATE.value,
                ),
            )
            self._connection.executemany(
                """
                INSERT INTO rag_chunks (
                    index_id, chunk_id, document_id, document_version, document_title,
                    document_hash, source_status, locator, text, content_hash, vector_json
                    , clinical_domain, applicable_rule_ids_json, review_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        metadata.index_id,
                        embedded.chunk.chunk_id,
                        embedded.chunk.document_id,
                        embedded.chunk.document_version,
                        embedded.chunk.document_title,
                        embedded.chunk.document_hash,
                        embedded.chunk.source_status.value,
                        embedded.chunk.locator,
                        embedded.chunk.text,
                        embedded.chunk.content_hash,
                        json.dumps(embedded.vector),
                        embedded.chunk.clinical_domain,
                        json.dumps(embedded.chunk.applicable_rule_ids),
                        embedded.chunk.review_status,
                    )
                    for embedded in embedded_chunks
                ],
            )

    def activate(self, index_id: str, approval: IndexApproval) -> None:
        row = self._connection.execute(
            "SELECT status FROM rag_indexes WHERE index_id = ?",
            (index_id,),
        ).fetchone()
        if row is None:
            raise ValueError("candidate index does not exist")
        unapproved_count = self._connection.execute(
            """
            SELECT COUNT(*) AS count FROM rag_chunks
            WHERE index_id = ? AND source_status != ?
            """,
            (index_id, EvidenceStatus.APPROVED.value),
        ).fetchone()["count"]
        if unapproved_count:
            raise ValueError("all source documents must be approved before activation")
        with self._connection:
            self._connection.execute(
                """
                UPDATE rag_indexes
                SET status = ?, reviewer = ?, reviewed_at = ?
                WHERE index_id = ?
                """,
                (
                    IndexStatus.ACTIVE.value,
                    approval.reviewer,
                    approval.reviewed_at.isoformat(),
                    index_id,
                ),
            )

    def index_record(self, index_id: str) -> sqlite3.Row | None:
        return self._connection.execute(
            "SELECT * FROM rag_indexes WHERE index_id = ?",
            (index_id,),
        ).fetchone()

    def chunks(self, index_id: str) -> tuple[EmbeddedChunk, ...]:
        rows = self._connection.execute(
            "SELECT * FROM rag_chunks WHERE index_id = ? ORDER BY chunk_id",
            (index_id,),
        ).fetchall()
        embedded_chunks: list[EmbeddedChunk] = []
        for row in rows:
            columns = frozenset(row.keys())
            embedded_chunks.append(
                EmbeddedChunk(
                    chunk=EvidenceChunk(
                        chunk_id=row["chunk_id"],
                        document_id=row["document_id"],
                        document_version=row["document_version"],
                        document_title=row["document_title"],
                        document_hash=row["document_hash"],
                        source_status=EvidenceStatus(row["source_status"]),
                        locator=row["locator"],
                        text=row["text"],
                        content_hash=row["content_hash"],
                        clinical_domain=(
                            row["clinical_domain"]
                            if "clinical_domain" in columns
                            else "unclassified"
                        ),
                        applicable_rule_ids=tuple(
                            json.loads(row["applicable_rule_ids_json"])
                            if "applicable_rule_ids_json" in columns
                            else ()
                        ),
                        review_status=(
                            row["review_status"] if "review_status" in columns else "approved"
                        ),
                    ),
                    vector=tuple(json.loads(row["vector_json"])),
                )
            )
        return tuple(embedded_chunks)

    def close(self) -> None:
        self._connection.close()


class RagPipeline:
    def __init__(self, store: SqliteVectorStore, embedding: EmbeddingProvider) -> None:
        self._store = store
        self._embedding = embedding

    def build_candidate(
        self,
        metadata: RagIndexMetadata,
        chunks: tuple[EvidenceChunk, ...],
    ) -> None:
        embedded_chunks = tuple(
            EmbeddedChunk(chunk=chunk, vector=self._embedding.embed(chunk.text)) for chunk in chunks
        )
        dimensions = {len(item.vector) for item in embedded_chunks}
        if not embedded_chunks or dimensions == {0} or len(dimensions) != 1:
            raise ValueError("candidate index requires consistent non-empty vectors")
        self._store.create_candidate(metadata, embedded_chunks)

    def activate(self, index_id: str, approval: IndexApproval) -> None:
        self._store.activate(index_id, approval)

    def retrieve(self, index_id: str, query: str, top_k: int = 3) -> RetrievalResult:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        index = self._store.index_record(index_id)
        if index is None or index["status"] != IndexStatus.ACTIVE.value:
            return RetrievalResult(
                status=RetrievalStatus.CONFIGURATION_BLOCKED,
                blockers=("index_not_active",),
            )
        if index["embedding_model"] != self._embedding.model:
            return RetrievalResult(
                status=RetrievalStatus.CONFIGURATION_BLOCKED,
                blockers=("embedding_model_mismatch",),
            )

        return _rank_chunks(
            self._store,
            self._embedding,
            index_id,
            query,
            top_k,
            ExecutionMode.PRODUCT,
            min_score=0.0,
        )


class AblationRagPipeline:
    """Search an explicitly marked candidate index without activating product RAG."""

    def __init__(self, store: SqliteVectorStore, embedding: EmbeddingProvider) -> None:
        self._store = store
        self._embedding = embedding

    def retrieve_candidate(
        self,
        index_id: str,
        query: str,
        top_k: int = 3,
        min_score: float = 0.1,
    ) -> RetrievalResult:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        if not 0.0 <= min_score <= 1.0:
            raise ValueError("min_score must be between 0 and 1")
        index = self._store.index_record(index_id)
        if index is None or index["status"] != IndexStatus.CANDIDATE.value:
            return RetrievalResult(
                status=RetrievalStatus.CONFIGURATION_BLOCKED,
                blockers=("candidate_index_missing",),
                execution_mode=ExecutionMode.ABLATION,
            )
        if not str(index["version"]).endswith("-ablation") or not str(
            index["manifest_version"]
        ).endswith("-ablation"):
            return RetrievalResult(
                status=RetrievalStatus.CONFIGURATION_BLOCKED,
                blockers=("index_not_ablation",),
                execution_mode=ExecutionMode.ABLATION,
            )
        if index["embedding_model"] != self._embedding.model:
            return RetrievalResult(
                status=RetrievalStatus.CONFIGURATION_BLOCKED,
                blockers=("embedding_model_mismatch",),
                execution_mode=ExecutionMode.ABLATION,
            )
        return _rank_chunks(
            self._store,
            self._embedding,
            index_id,
            query,
            top_k,
            ExecutionMode.ABLATION,
            min_score=min_score,
        )


def _rank_chunks(
    store: SqliteVectorStore,
    embedding: EmbeddingProvider,
    index_id: str,
    query: str,
    top_k: int,
    execution_mode: ExecutionMode,
    min_score: float,
) -> RetrievalResult:
    query_vector = embedding.embed(query)
    query_norm = math.sqrt(sum(value * value for value in query_vector))
    if query_norm == 0:
        return RetrievalResult(
            status=RetrievalStatus.NO_EVIDENCE,
            execution_mode=execution_mode,
        )

    matches: list[RetrievalMatch] = []
    for embedded in store.chunks(index_id):
        if embedded.chunk.source_status != EvidenceStatus.APPROVED:
            continue
        if len(embedded.vector) != len(query_vector):
            return RetrievalResult(
                status=RetrievalStatus.CONFIGURATION_BLOCKED,
                blockers=("index_vector_invalid",),
                execution_mode=execution_mode,
            )
        vector_norm = math.sqrt(sum(value * value for value in embedded.vector))
        if vector_norm == 0:
            continue
        score = sum(
            query_value * chunk_value
            for query_value, chunk_value in zip(query_vector, embedded.vector, strict=True)
        ) / (query_norm * vector_norm)
        if score > 0 and score >= min_score:
            matches.append(RetrievalMatch(chunk=embedded.chunk, score=score))

    if not matches:
        return RetrievalResult(
            status=RetrievalStatus.NO_EVIDENCE,
            execution_mode=execution_mode,
        )
    ordered = tuple(sorted(matches, key=lambda item: (-item.score, item.chunk.chunk_id))[:top_k])
    return RetrievalResult(
        status=RetrievalStatus.GROUNDED,
        matches=ordered,
        execution_mode=execution_mode,
    )

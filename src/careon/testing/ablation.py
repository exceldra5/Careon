"""Reusable builders for local-only ablation scripts and tests."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import Any

from careon.rag.ablation import AblationCorpusLoader
from careon.rag.pipeline import (
    AblationRagPipeline,
    EmbeddingProvider,
    HashingEmbeddingProvider,
    RagIndexMetadata,
    RagPipeline,
    SqliteVectorStore,
)
from careon.rag.providers import OllamaEmbeddingProvider, OllamaEmbeddingSettings


def create_embedding_provider(
    provider: str,
    *,
    dimensions: int,
    model: str = "qwen3-embedding:0.6b",
    base_url: str = "http://127.0.0.1:11434",
    timeout_seconds: float = 60.0,
) -> EmbeddingProvider:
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


def build_ablation_index(
    manifest_path: Path,
    sections_path: Path,
    database_path: Path,
    *,
    index_id: str,
    dimensions: int = 384,
    embedding: EmbeddingProvider | None = None,
    query: str | None = None,
    top_k: int = 3,
    min_score: float = 0.1,
) -> dict[str, Any]:
    corpus = AblationCorpusLoader().load(manifest_path, sections_path)
    active_embedding = embedding or HashingEmbeddingProvider(dimensions=dimensions)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=database_path.parent,
        prefix=f".{database_path.stem}-",
        suffix=database_path.suffix,
        delete=False,
    ) as temporary_file:
        temporary_database_path = Path(temporary_file.name)

    store = SqliteVectorStore(temporary_database_path)
    build_succeeded = False
    try:
        store.initialize()
        metadata = RagIndexMetadata(
            index_id=index_id,
            version=corpus.corpus_version,
            manifest_version=corpus.manifest_version,
            embedding_model=active_embedding.model,
        )
        RagPipeline(store, active_embedding).build_candidate(metadata, corpus.chunks)
        result: dict[str, Any] = {
            "execution_mode": "ablation",
            "index_status": "candidate",
            "index_id": index_id,
            "index_version": corpus.corpus_version,
            "manifest_version": corpus.manifest_version,
            "embedding_model": active_embedding.model,
            "chunk_count": len(corpus.chunks),
            "database_path": str(database_path),
        }
        if query is not None:
            retrieval = AblationRagPipeline(store, active_embedding).retrieve_candidate(
                index_id,
                query,
                top_k=top_k,
                min_score=min_score,
            )
            result["query"] = query
            result["min_score"] = min_score
            result["retrieval"] = {
                "status": retrieval.status.value,
                "blockers": list(retrieval.blocker_codes),
                "matches": [
                    {
                        "document_id": match.chunk.document_id,
                        "document_version": match.chunk.document_version,
                        "location_id": match.chunk.locator,
                        "chunk_id": match.chunk.chunk_id,
                        "score": round(match.score, 8),
                    }
                    for match in retrieval.matches
                ],
            }
        build_succeeded = True
    finally:
        store.close()
        if not build_succeeded:
            temporary_database_path.unlink(missing_ok=True)

    if not build_succeeded:
        raise RuntimeError("ablation index build did not complete")
    try:
        temporary_database_path.replace(database_path)
    except OSError:
        temporary_database_path.unlink(missing_ok=True)
        raise

    result["database_sha256"] = hashlib.sha256(database_path.read_bytes()).hexdigest()
    return result


__all__ = ["build_ablation_index", "create_embedding_provider"]

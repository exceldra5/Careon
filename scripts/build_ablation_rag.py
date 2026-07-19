#!/usr/bin/env python3
"""Build and optionally query the local-only fever/infection ablation index."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

from careon.rag.ablation import AblationCorpusLoader
from careon.rag.pipeline import (
    AblationRagPipeline,
    HashingEmbeddingProvider,
    RagIndexMetadata,
    RagPipeline,
    SqliteVectorStore,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"
DEFAULT_SECTIONS = (
    ROOT / "data/evidence/pending-permission/2026-07-19/ablation/fever-infection-sections-v0.1.json"
)
DEFAULT_DATABASE = ROOT / "data/vector-db/local-ablation/fever-infection-v0.1.sqlite3"
DEFAULT_INDEX_ID = "CAREON_FEVER_INFECTION_V01_ABLATION"


def build_ablation_index(
    manifest_path: Path,
    sections_path: Path,
    database_path: Path,
    *,
    index_id: str = DEFAULT_INDEX_ID,
    dimensions: int = 384,
    query: str | None = None,
    top_k: int = 3,
    min_score: float = 0.1,
) -> dict[str, Any]:
    corpus = AblationCorpusLoader().load(manifest_path, sections_path)
    embedding = HashingEmbeddingProvider(dimensions=dimensions)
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
            embedding_model=embedding.model,
        )
        RagPipeline(store, embedding).build_candidate(metadata, corpus.chunks)
        result: dict[str, Any] = {
            "execution_mode": "ablation",
            "index_status": "candidate",
            "index_id": index_id,
            "index_version": corpus.corpus_version,
            "manifest_version": corpus.manifest_version,
            "embedding_model": embedding.model,
            "chunk_count": len(corpus.chunks),
            "database_path": str(database_path),
        }
        if query is not None:
            retrieval = AblationRagPipeline(store, embedding).retrieve_candidate(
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--sections", type=Path, default=DEFAULT_SECTIONS)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--index-id", default=DEFAULT_INDEX_ID)
    parser.add_argument("--dimensions", type=int, default=384)
    parser.add_argument("--query")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--min-score", type=float, default=0.1)
    arguments = parser.parse_args()

    result = build_ablation_index(
        arguments.manifest,
        arguments.sections,
        arguments.database,
        index_id=arguments.index_id,
        dimensions=arguments.dimensions,
        query=arguments.query,
        top_k=arguments.top_k,
        min_score=arguments.min_score,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

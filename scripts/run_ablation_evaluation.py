#!/usr/bin/env python3
"""Compare Rule-only, RAG-only, and Rule+RAG on one synthetic suite."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from careon.evaluation.ablation import (
    AblationEvaluationReport,
    AblationEvaluationRunner,
    AblationEvaluationStatus,
    AblationSuiteLoader,
    write_ablation_report,
)
from careon.rag.pipeline import AblationRagPipeline, EmbeddingProvider, SqliteVectorStore
from careon.rules.ablation import AblationRuleSetLoader
from careon.testing.ablation import build_ablation_index, create_embedding_provider

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"
DEFAULT_SECTIONS = (
    ROOT / "data/evidence/pending-permission/2026-07-19/ablation/fever-infection-sections-v0.1.json"
)
DEFAULT_DATABASE = ROOT / "data/vector-db/local-ablation/fever-infection-v0.1.sqlite3"
DEFAULT_INDEX_ID = "CAREON_FEVER_INFECTION_V01_ABLATION"
DEFAULT_SUITE = ROOT / "data/ablation/cases/fever-infection-en-v0.1.json"
DEFAULT_RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"


def run_ablation_evaluation(
    *,
    suite_path: Path,
    rules_path: Path,
    manifest_path: Path,
    sections_path: Path,
    database_path: Path,
    embedding: EmbeddingProvider,
    index_id: str = DEFAULT_INDEX_ID,
    top_k: int = 3,
    min_score: float = 0.1,
) -> AblationEvaluationReport:
    build_result = build_ablation_index(
        manifest_path,
        sections_path,
        database_path,
        index_id=index_id,
        embedding=embedding,
    )
    snapshot = AblationSuiteLoader().load(suite_path)
    ruleset = AblationRuleSetLoader().load(rules_path, manifest_path)
    store = SqliteVectorStore(database_path)
    try:
        store.initialize()
        retriever = AblationRagPipeline(store, embedding)
        return AblationEvaluationRunner().run(
            snapshot,
            ruleset=ruleset,
            retriever=retriever,
            index_id=index_id,
            runtime_versions={
                "database_sha256": str(build_result["database_sha256"]),
                "embedding": embedding.model,
                "index": str(build_result["index_version"]),
                "manifest": str(build_result["manifest_version"]),
                "rules": ruleset.version,
                "suite": snapshot.suite_version,
            },
            top_k=top_k,
            min_score=min_score,
        )
    finally:
        store.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, default=DEFAULT_SUITE)
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--sections", type=Path, default=DEFAULT_SECTIONS)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--index-id", default=DEFAULT_INDEX_ID)
    parser.add_argument("--provider", choices=("hashing", "ollama"), default="hashing")
    parser.add_argument("--dimensions", type=int, default=384)
    parser.add_argument("--model", default="qwen3-embedding:0.6b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--min-score", type=float, default=0.1)
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args()

    embedding = create_embedding_provider(
        arguments.provider,
        dimensions=arguments.dimensions,
        model=arguments.model,
        base_url=arguments.base_url,
        timeout_seconds=arguments.timeout_seconds,
    )
    report = run_ablation_evaluation(
        suite_path=arguments.suite,
        rules_path=arguments.rules,
        manifest_path=arguments.manifest,
        sections_path=arguments.sections,
        database_path=arguments.database,
        embedding=embedding,
        index_id=arguments.index_id,
        top_k=arguments.top_k,
        min_score=arguments.min_score,
    )
    if arguments.output is not None:
        write_ablation_report(report, arguments.output)
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    return 0 if report.status == AblationEvaluationStatus.TECHNICAL_PASS else 1


if __name__ == "__main__":
    raise SystemExit(main())

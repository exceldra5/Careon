#!/usr/bin/env python3
"""Build and optionally query the local-only fever/infection ablation index."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from careon.testing.ablation import build_ablation_index, create_embedding_provider

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"
DEFAULT_SECTIONS = (
    ROOT / "data/evidence/pending-permission/2026-07-19/ablation/fever-infection-sections-v0.1.json"
)
DEFAULT_DATABASE = ROOT / "data/vector-db/local-ablation/fever-infection-v0.1.sqlite3"
DEFAULT_INDEX_ID = "CAREON_FEVER_INFECTION_V01_ABLATION"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--sections", type=Path, default=DEFAULT_SECTIONS)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--index-id", default=DEFAULT_INDEX_ID)
    parser.add_argument("--provider", choices=("hashing", "ollama"), default="hashing")
    parser.add_argument("--dimensions", type=int, default=384)
    parser.add_argument("--model", default="qwen3-embedding:0.6b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--query")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--min-score", type=float, default=0.1)
    arguments = parser.parse_args()
    embedding = create_embedding_provider(
        arguments.provider,
        dimensions=arguments.dimensions,
        model=arguments.model,
        base_url=arguments.base_url,
        timeout_seconds=arguments.timeout_seconds,
    )

    result = build_ablation_index(
        arguments.manifest,
        arguments.sections,
        arguments.database,
        index_id=arguments.index_id,
        dimensions=arguments.dimensions,
        embedding=embedding,
        query=arguments.query,
        top_k=arguments.top_k,
        min_score=arguments.min_score,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

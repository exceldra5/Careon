#!/usr/bin/env python3
"""Export a human-readable, read-only view of a local ablation Vector DB."""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Sequence
from dataclasses import asdict
from io import StringIO
from pathlib import Path
from typing import Any

from careon.rag.inspector import AblationVectorInspector
from careon.testing.ablation import create_embedding_provider

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = ROOT / "data/vector-db/local-ablation/fever-infection-v0.1.sqlite3"
DEFAULT_INDEX_ID = "CAREON_FEVER_INFECTION_V01_ABLATION"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--index-id", default=DEFAULT_INDEX_ID)
    parser.add_argument("--provider", choices=("hashing", "ollama"), default="ollama")
    parser.add_argument("--dimensions", type=int, default=384)
    parser.add_argument("--model", default="qwen3-embedding:0.6b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--query")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--min-score", type=float, default=0.1)
    parser.add_argument("--format", choices=("json", "markdown", "csv"), default="json")
    parser.add_argument("--output", type=Path)
    return parser


def collect_export(arguments: argparse.Namespace) -> dict[str, Any]:
    embedding = create_embedding_provider(
        arguments.provider,
        dimensions=arguments.dimensions,
        model=arguments.model,
        base_url=arguments.base_url,
        timeout_seconds=arguments.timeout_seconds,
    )
    inspector = AblationVectorInspector(
        database_path=arguments.database,
        index_id=arguments.index_id,
        embedding=embedding,
    )
    payload: dict[str, Any] = {
        "summary": asdict(inspector.summary()),
        "chunks": [asdict(chunk) for chunk in inspector.list_chunks()],
    }
    if arguments.query:
        payload["search"] = asdict(
            inspector.search(
                arguments.query,
                top_k=arguments.top_k,
                min_score=arguments.min_score,
            )
        )
    return payload


def render_export(payload: dict[str, Any], output_format: str) -> str:
    if output_format == "json":
        return json.dumps(payload, ensure_ascii=False, indent=2)
    if output_format == "markdown":
        return _render_markdown(payload)
    if output_format == "csv":
        return _render_csv(payload)
    raise ValueError(f"unsupported output format: {output_format}")


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# CareON Vector DB inspection",
        "",
        "> Local ablation artifact. Not for clinical use.",
        "",
        f"- Index: `{summary['index_id']}`",
        f"- Status: `{summary['status']}` / `{summary['execution_mode']}`",
        f"- Version: `{summary['version']}`",
        f"- Manifest: `{summary['manifest_version']}`",
        f"- Embedding: `{summary['embedding_model']}`",
        f"- Documents: {summary['document_count']}",
        f"- Chunks: {summary['chunk_count']}",
        f"- Dimensions: {summary['dimensions']}",
        "",
        "## Chunks",
        "",
    ]
    for chunk in payload["chunks"]:
        lines.extend(
            [
                f"### {chunk['document_id']} - {chunk['locator']}",
                "",
                f"- Title: {chunk['document_title']}",
                f"- Version: `{chunk['document_version']}`",
                f"- Chunk: `{chunk['chunk_id']}`",
                f"- Status: `{chunk['source_status']}`",
                "",
                str(chunk["text_preview"]),
                "",
            ]
        )
    search = payload.get("search")
    if isinstance(search, dict):
        lines.extend(["## Search", "", f"Query: {search['query']}", ""])
        for match in search["matches"]:
            lines.append(f"- `{match['score']:.4f}` {match['document_id']} / {match['locator']}")
    return "\n".join(lines).rstrip()


def _render_csv(payload: dict[str, Any]) -> str:
    stream = StringIO(newline="")
    fieldnames = [
        "index_id",
        "index_version",
        "embedding_model",
        "chunk_id",
        "document_id",
        "document_version",
        "document_title",
        "locator",
        "source_status",
        "text_preview",
        "character_count",
        "dimensions",
    ]
    writer = csv.DictWriter(stream, fieldnames=fieldnames)
    writer.writeheader()
    summary = payload["summary"]
    for chunk in payload["chunks"]:
        writer.writerow(
            {
                "index_id": summary["index_id"],
                "index_version": summary["version"],
                "embedding_model": summary["embedding_model"],
                **{key: chunk[key] for key in fieldnames if key in chunk},
            }
        )
    return stream.getvalue().rstrip()


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    rendered = render_export(collect_export(arguments), arguments.format)
    if arguments.output is None:
        print(rendered)
    else:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(f"{rendered}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

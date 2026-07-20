#!/usr/bin/env python3
"""Check local prerequisites for the public or local-clinical CareON demo."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from careon.rag.inspector import AblationVectorInspector, VectorInspectorUnavailable
from careon.rag.pipeline import EmbeddingProvider, HashingEmbeddingProvider
from careon.rag.providers import OllamaEmbeddingProvider, OllamaEmbeddingSettings

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DATABASE = ROOT / "data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3"
PUBLIC_INDEX_ID = "CAREON_PUBLIC_TECHNICAL_DEMO_V01"
PUBLIC_INDEX_VERSION = "multi-pghd-shareable-v0.1-ablation"
CLINICAL_DATABASE = ROOT / "data/vector-db/local-ablation/multi-pghd-v0.1.sqlite3"
CLINICAL_INDEX_ID = "CAREON_MULTI_PGHD_V01_ABLATION"
CLINICAL_INDEX_VERSION = "multi-pghd-v0.1-ablation"


@dataclass(frozen=True)
class PreflightCheck:
    name: str
    ok: bool
    detail: str


def inspect_vector_readiness(
    *,
    database_path: Path,
    index_id: str,
    expected_version: str,
    embedding: EmbeddingProvider,
) -> PreflightCheck:
    if not database_path.is_file():
        return PreflightCheck(
            name="Vector DB",
            ok=False,
            detail=f"Vector DB가 없습니다: {database_path}",
        )
    try:
        summary = AblationVectorInspector(
            database_path=database_path,
            index_id=index_id,
            embedding=embedding,
            expected_version=expected_version,
        ).summary()
    except VectorInspectorUnavailable as error:
        message = str(error)
        labels = {
            "version mismatch": "Vector DB 버전이 실행 설정과 다릅니다",
            "embedding model": "Vector DB embedding 모델 또는 차원이 실행 설정과 다릅니다",
            "does not exist": "지정한 Vector DB index가 없습니다",
        }
        detail = next((value for key, value in labels.items() if key in message), message)
        return PreflightCheck(name="Vector DB", ok=False, detail=detail)
    return PreflightCheck(
        name="Vector DB",
        ok=True,
        detail=(f"{summary.chunk_count}개 청크 · {summary.version} · {summary.embedding_model}"),
    )


def _executable_check(name: str) -> PreflightCheck:
    path = shutil.which(name)
    return PreflightCheck(
        name=name,
        ok=path is not None,
        detail=path or f"{name} 실행 파일을 PATH에서 찾지 못했습니다",
    )


def _ollama_models(base_url: str, required: tuple[str, ...]) -> PreflightCheck:
    try:
        with urlopen(f"{base_url.rstrip('/')}/api/tags", timeout=3) as response:  # noqa: S310
            payload = json.load(response)
    except (OSError, URLError, ValueError, json.JSONDecodeError):
        return PreflightCheck(
            name="Ollama 모델",
            ok=False,
            detail="Ollama API에 연결할 수 없습니다. ollama serve 실행 상태를 확인하세요",
        )
    installed = {
        item.get("name")
        for item in payload.get("models", [])
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    missing = [model for model in required if model not in installed]
    return PreflightCheck(
        name="Ollama 모델",
        ok=not missing,
        detail=(
            "필수 모델 준비 완료" if not missing else f"필수 모델이 없습니다: {', '.join(missing)}"
        ),
    )


def run_preflight(mode: str, base_url: str) -> tuple[PreflightCheck, ...]:
    checks = [
        PreflightCheck(
            name="Python",
            ok=sys.version_info >= (3, 12),
            detail=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        ),
        _executable_check("flutter"),
        _executable_check("ollama"),
    ]
    if mode == "public":
        database = PUBLIC_DATABASE
        index_id = PUBLIC_INDEX_ID
        version = PUBLIC_INDEX_VERSION
        embedding: EmbeddingProvider = HashingEmbeddingProvider(dimensions=384)
        required_models = ("qwen3.5:4b",)
    else:
        database = CLINICAL_DATABASE
        index_id = CLINICAL_INDEX_ID
        version = CLINICAL_INDEX_VERSION
        embedding = OllamaEmbeddingProvider(
            OllamaEmbeddingSettings(
                model="qwen3-embedding:0.6b",
                dimensions=384,
                base_url=base_url,
            )
        )
        required_models = ("qwen3.5:4b", "qwen3-embedding:0.6b")
    checks.append(_ollama_models(base_url, required_models))
    checks.append(
        inspect_vector_readiness(
            database_path=database,
            index_id=index_id,
            expected_version=version,
            embedding=embedding,
        )
    )
    return tuple(checks)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("public", "clinical"), default="public")
    parser.add_argument("--ollama-base-url", default="http://127.0.0.1:11434")
    arguments = parser.parse_args()
    checks = run_preflight(arguments.mode, arguments.ollama_base_url)
    for check in checks:
        label = "통과" if check.ok else "확인 필요"
        print(f"[{label}] {check.name}: {check.detail}")
    if arguments.mode == "public" and not PUBLIC_DATABASE.is_file():
        print(
            "[준비 명령] .venv/bin/python scripts/build_ablation_rag.py "
            "--sections data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json "
            "--database data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3 "
            "--index-id CAREON_PUBLIC_TECHNICAL_DEMO_V01 --provider hashing"
        )
    return 0 if all(check.ok for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())

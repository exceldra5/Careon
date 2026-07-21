#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
PYTHON="${ROOT_DIR}/.venv/bin/python"

if [[ ! -x "${PYTHON}" ]]; then
  echo "Missing .venv. Follow the README setup steps first." >&2
  exit 1
fi

cd "${ROOT_DIR}"
"${PYTHON}" scripts/warm_ollama.py --model qwen3.5:4b

export CAREON_ABLATION_DEMO_ENABLED=true
export CAREON_ABLATION_INSPECTOR_ENABLED=false
export CAREON_ABLATION_VECTOR_DATABASE=data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3
export CAREON_ABLATION_VECTOR_INDEX_ID=CAREON_PUBLIC_TECHNICAL_DEMO_V01
export CAREON_ABLATION_VECTOR_INDEX_VERSION=multi-pghd-shareable-v0.1-ablation
export CAREON_ABLATION_EMBEDDING_PROVIDER=hashing
export CAREON_ABLATION_EMBEDDING_DIMENSIONS=384
export CAREON_ABLATION_LLM_MODEL=qwen3.5:4b

exec "${PYTHON}" -m uvicorn careon.api.app:create_default_app \
  --factory \
  --host 127.0.0.1 \
  --port 8000

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Missing .venv. Follow the README setup steps first."
}

Set-Location $Root
& $Python scripts\warm_ollama.py --model qwen3.5:4b

$env:CAREON_ABLATION_DEMO_ENABLED = "true"
$env:CAREON_ABLATION_INSPECTOR_ENABLED = "false"
$env:CAREON_ABLATION_VECTOR_DATABASE = "data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3"
$env:CAREON_ABLATION_VECTOR_INDEX_ID = "CAREON_PUBLIC_TECHNICAL_DEMO_V01"
$env:CAREON_ABLATION_VECTOR_INDEX_VERSION = "multi-pghd-shareable-v0.1-ablation"
$env:CAREON_ABLATION_EMBEDDING_PROVIDER = "hashing"
$env:CAREON_ABLATION_EMBEDDING_DIMENSIONS = "384"
$env:CAREON_ABLATION_LLM_MODEL = "qwen3.5:4b"

& $Python -m uvicorn careon.api.app:create_default_app --factory --host 127.0.0.1 --port 8000

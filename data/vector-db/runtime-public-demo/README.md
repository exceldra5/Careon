# Public reproducible Vector DB

`multi-pghd-shareable-v0.1.sqlite3` is a deterministic candidate index built only from the three
CC BY 4.0 excerpts in
`data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json`.

- Index ID: `CAREON_PUBLIC_TECHNICAL_DEMO_V01`
- Index version: `multi-pghd-shareable-v0.1-ablation`
- Embedding: `careon-hashing-chargram-v1:384`
- Chunk count: `3`
- SQLite SHA-256: `93bcb3a7b2c49232bfa0c38c78edc5a923941231986a211f4b4ab36333c969bd`
- Clinical status: candidate technical fixture, not an active clinical index

Rebuild from the repository root:

```sh
python scripts/build_ablation_rag.py \
  --sections data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json \
  --database data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3 \
  --index-id CAREON_PUBLIC_TECHNICAL_DEMO_V01 \
  --provider hashing \
  --dimensions 384
```

The build is reproducible without Ollama. The local clinical index remains excluded because it
contains text derived from sources without confirmed public redistribution permission.

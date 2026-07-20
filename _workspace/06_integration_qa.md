# CareON Preclinical Integration QA

## Status

- Backend/Flutter technical contract: `pass`
- Product integration readiness: `blocked`

## Contract Checks

- API and Flutter share the exact six decision status wire values.
- Session messages and audit events preserve the same trace ID.
- Runtime artifact versions are attached to decision audit events.
- Citation fields preserve document ID, version, locator, and chunk ID.
- local Flutter origins are allowlisted without wildcard CORS.
- invalid input and missing sessions use safe error envelopes without internal paths.
- `needs_info`, `abstain`, and `configuration_blocked` remain distinct.
- the default app has no configured clinical processor or active artifact set.
- the explicit local ablation mode connects qwen extraction, deterministic rules, and candidate RAG.
- the Flutter main form uses only the synthetic ablation routes and displays model/artifact versions.
- the product message route still returns `configuration_blocked` while ablation execution is enabled.

## Boundary

The synthetic active fixture stack exists only under temporary test directories. It cannot
advance `_workspace/01_evidence_manifest_review.md`,
`_workspace/02_clinical_rules_review.md`, or `_workspace/03_contract_review.md` to `pass`.

The local E2E suite verified the urgent rule-first path, grounded candidate citation path,
audit hash-chain integrity, local CORS allowlist, and backend/Flutter enum parity.

The 2026-07-20 local smoke test additionally verified Korean synthetic input through
`qwen3.5:4b`, `fever-infection-v0.1-ablation`, and
`ollama/qwen3-embedding:0.6b:384`. It is reproducibility evidence for the prototype only, not
clinical validation.

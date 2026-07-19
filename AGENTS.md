# CareON Repository Guide

## What

- CareON is a safety-control prototype for post-discharge AML support; it is not a diagnostic or treatment system.
- The product plan is `docs/careon_구현_및_하네스_계획.md` and the collaboration contract is `docs/harness/careon/team-spec.md`.
- Track approved shareable evidence, extracted values, chunks, retrieval previews, and vector indexes under `data/` according to `data/README.md`.
- Repo-local workflow skills live under `.agents/skills/`; inspectable handoffs live under `_workspace/`.

## Why

- LLM output must never substitute for approved clinical rules, evidence, or human clinical review.
- Real patient data, unlicensed guideline files, and clinical thresholds inferred by an agent must not enter the repository.
- Publicly tracked source and derived data require confirmed redistribution permission and provenance metadata.

## How

- Create the local environment: `python3 -m venv .venv && source .venv/bin/activate`
- Install development dependencies: `python -m pip install -e '.[dev]'`
- Run every local quality gate: `python scripts/run_quality_gates.py`
- Validate only the harness: `python scripts/validate_harness.py`
- Run only backend tests with coverage: `python -m pytest --cov=careon`
- Do not enter product Phase 3 until evidence, rules, and Golden scenarios have explicit medical-review approval.
- Follow the global commit convention in `~/.codex/rules/ecc/common/git-workflow.md`.
- Write commit descriptions in Korean using `[<branch>] <gitmoji> <description>`; keep the description concise and imperative.
- For workflow detail, read `.agents/skills/careon-orchestrator/SKILL.md`.
- Reserve the ignored `README.local.md` for machine-specific paths and local troubleshooting notes, not canonical project guidance.

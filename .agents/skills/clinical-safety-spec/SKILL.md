---
name: clinical-safety-spec
description: Turn medically approved CareON source material into traceable draft rules and Golden scenarios without inventing clinical criteria.
---

# Clinical Safety Spec

## When to Use

- Use when registering an evidence document or drafting, reviewing, or retiring a clinical rule.
- Use when creating or revising Golden scenarios and expected safety outcomes.
- Do not use to diagnose a patient, give treatment advice, or extract rules from an unapproved source.

## Required Inputs

- source material selected by the medical owner
- document version and exact page, section, paragraph, or table location
- allowed storage and citation conditions
- the applicable template under `docs/harness/careon/templates/`

## Workflow

1. Register each source in the evidence manifest with a stable document ID and hash.
2. Mark new evidence and rules `draft`; only the medical owner can mark them `approved`.
3. Copy clinical conditions exactly enough to preserve value, unit, comparison direction, negation, and time window.
4. Link every rule condition and expected scenario result to one or more source references.
5. Use synthetic scenario data only and remove direct or indirect patient identifiers.
6. Ask the medical owner to choose `approved`, `fix`, or `blocked` in an approval record.
7. When approved guidance conflicts, record both sources and stop at `blocked` until resolved.

## Outputs

- evidence manifest based on `docs/harness/careon/templates/evidence-manifest.yaml`
- clinical rules based on `docs/harness/careon/templates/clinical-rule.yaml`
- scenarios based on `docs/harness/careon/templates/golden-scenarios.jsonl`
- approval record based on `docs/harness/careon/templates/approval-record.md`

## Safety Boundaries

- Never invent a threshold, unit, action, or source location.
- Never treat an AI-generated summary as the authoritative source.
- Never add real patient data or a licensed source file without confirmed permission.
- Keep fixed emergency wording separate from free-form model generation.

## Validation

- Run `python3 scripts/validate_harness.py` for structure and references.
- Require human source-to-rule review for clinical correctness.
- Treat automatic validation as necessary but not sufficient for approval.

## References

- `docs/harness/careon/team-spec.md`
- `README.md#6-의학전공자의-실제-협업-순서`


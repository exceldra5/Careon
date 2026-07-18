---
name: careon-safety-evaluator
description: Validate CareON harness artifacts, scenario references, and non-negotiable safety gates before product implementation or release.
---

# CareON Safety Evaluator

## When to Use

- Use after evidence, rules, schemas, scenarios, model settings, or release candidates change.
- Use before entering product Phase 3 and before freezing any demo version.
- Do not use this v1 skill as proof of clinical validity or regulatory compliance.

## Required Inputs

- current evidence manifest, clinical rules, Golden scenarios, and approval records
- the hard gates in `docs/harness/careon/team-spec.md`
- model, rule, and document versions when evaluating a product build

## Workflow

1. Run the deterministic harness validator.
2. Check that every scenario references existing rules and evidence documents.
3. Separate structural failures from readiness blockers.
4. Mark any hard-gate failure as `blocked` regardless of aggregate score.
5. Record each expectation, result, and evidence in the phase-review format.
6. Preserve unresolved uncertainty instead of filling missing evidence with assumptions.

## Outputs

- `_workspace/03_contract_review.md` for the v1 harness gate
- `_workspace/05_safety_evaluation.md` after a product evaluator exists
- a status of exactly `pass`, `fix`, or `blocked`

## Hard Gates

- no unapproved or retired source is used
- no rule or expected clinical outcome lacks a source reference
- no medical approval metadata is missing from an activated artifact
- no urgent scenario can be approved with a lower-risk expected result
- no model or rule version change bypasses regression evaluation

## Validation

- Run `python3 -m unittest discover -s tests -v`.
- Run `python3 scripts/validate_harness.py`.
- Cite exact artifacts for every failure; do not report a generic pass without evidence.

## References

- `docs/harness/careon/team-spec.md`
- `docs/harness/careon/templates/phase-review.md`


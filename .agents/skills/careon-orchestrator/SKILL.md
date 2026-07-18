---
name: careon-orchestrator
description: Coordinate CareON evidence, clinical-rule, scenario, implementation, and safety-review phases with explicit medical approval gates.
---

# CareON Orchestrator

## When to Use

- Use for work that advances the CareON implementation plan across one or more phases.
- Use when a request changes clinical evidence, rules, Golden scenarios, or a product release gate.
- Do not use for a one-off spelling correction that cannot affect clinical meaning or workflow state.

## Required Inputs

- `docs/careon_구현_및_하네스_계획.md`
- `docs/harness/careon/team-spec.md`
- the current `_workspace/` handoff files
- an explicit request naming the phase or desired outcome

## Workflow

1. Read `_workspace/00_scope.md` and identify the current gate.
2. Confirm that every required prior-phase artifact exists.
3. Route evidence and clinical-content work through `clinical-safety-spec`.
4. Route structural and hard-gate evaluation through `careon-safety-evaluator`.
5. Record the phase result as exactly one of `pass`, `fix`, or `blocked`.
6. Allow at most two `fix` cycles for the same review version.
7. Stop at `blocked` when evidence, medical approval, or a hard-gate result is missing.
8. Preserve the decision in the deterministic `_workspace/` handoff named by the team spec.

## Outputs

- `_workspace/01_evidence_manifest_review.md`
- `_workspace/02_clinical_rules_review.md`
- `_workspace/03_contract_review.md`
- later product-phase reports only after the Phase 3 entry gate passes

## Failure Policy

- Never infer clinical thresholds or approval decisions.
- Do not convert `blocked` to `pass` because a deadline is near.
- A reviewer conflict remains `blocked` until the medical owner records a resolution.
- A hard-gate failure cannot be offset by an average score.

## Validation

- Run `python3 scripts/validate_harness.py`.
- Check that each handoff cites the input artifact and reviewer decision it evaluated.
- Confirm that no product implementation phase starts without approved evidence, rules, and Golden scenarios.

## References

- `docs/harness/careon/team-spec.md`
- `README.md`


# CareON Harness Scope

## Current State

- Harness structure: `pass`
- Product Phase 3 readiness: `blocked`
- Block reason: approved evidence, approved clinical rules, and medically approved Golden scenarios are not yet present
- Pre-gate technical scaffolding: implemented and technically tested under the restrictions below

## Fixed MVP Decisions

- Clinical domain: fever and infection first
- Runtime target: local demo
- UI target: Flutter Web after the clinical gate passes
- Data: synthetic, non-identifiable scenarios only
- LLM policy: local-first with manually enabled low-cost API fallback later
- Medical approval: mandatory for evidence, active rules, and Golden scenarios

## Boundaries

- This harness must not invent clinical thresholds.
- A structural `pass` does not mean product-readiness `pass`.
- Product implementation starts only after the Phase 3 entry gate in `docs/harness/careon/team-spec.md` passes.
- Before that gate, code may provide only non-clinical infrastructure, generic contracts,
  clinically meaningless fixtures, and fail-closed integration paths.
- Missing approved artifacts must result in `configuration_blocked`; they must not
  produce a clinical status, action, fixed message, or grounded explanation.
- Candidate evidence, rules, scenarios, indexes, and model outputs cannot become
  active without the approvals required by the team spec.
- Tests executed before the gate prove technical behavior only and cannot be
  represented as medical validation, clinical safety, or release readiness.

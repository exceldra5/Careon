# CareON Harness Scope

## Current State

- Harness structure: implementation in progress
- Product Phase 3 readiness: `blocked`
- Block reason: approved evidence, approved clinical rules, and medically approved Golden scenarios are not yet present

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


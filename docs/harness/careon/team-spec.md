# CareON Harness Team Spec

## Goal

Create an inspectable collaboration path from approved medical evidence to implementation-ready rules and Golden scenarios. The harness coordinates work and blocks unsafe progression; it does not make clinical decisions.

## Pattern

- Outer pattern: sequential Pipeline
- Quality gate: Producer-Reviewer
- Default execution: one coordinator, no required agent delegation
- Medical content owner: human medical reviewer
- Final Phase 3 entry acceptance: coordinator confirms structural pass and medical approvals

## Roles

| Role | Responsibility | May approve clinical content? | Writes |
| --- | --- | --- | --- |
| Coordinator | phase order, handoffs, status, retry count | No | `_workspace/*_review.md` |
| Medical owner | source selection, rule and scenario review | Yes | approval record |
| Clinical spec producer | manifest, rule, scenario drafts | No | draft input artifacts |
| Safety evaluator | structural checks and hard-gate results | No | review report |
| Integration QA | compare producer and consumer contracts after product code exists | No | `_workspace/06_integration_qa.md` |

## Canonical Statuses

- `pass`: all completion conditions are met
- `fix`: bounded correction is possible; return to the same phase
- `blocked`: evidence, medical decision, permission, or hard-gate resolution is missing

Only the medical owner can approve clinical content. The coordinator can report approval but cannot create it.

## Phase Order

### Phase 0: Harness structure

- Inputs: product plan and this team spec
- Actions: validate skills, schemas, templates, handoff names, and failure behavior
- Output: `_workspace/00_scope.md`
- Completion: structural validation passes

### Phase 1: Evidence gate

- Inputs: medical-owner-selected source documents
- Actions: register metadata, permissions, hashes, and exact source locations
- Output: `_workspace/01_evidence_manifest_review.md`
- Completion: the medical owner approves the active evidence manifest

### Phase 2A: Rule gate

- Inputs: approved evidence manifest
- Actions: draft traceable clinical rules and review every condition
- Output: `_workspace/02_clinical_rules_review.md`
- Completion: the medical owner approves the active rules

### Phase 2B: Scenario and contract gate

- Inputs: approved rules and synthetic Golden scenarios
- Actions: validate references, expected outcomes, safety categories, and schemas
- Output: `_workspace/03_contract_review.md`
- Completion: the medical owner approves scenarios and all hard gates pass

### Pre-gate technical scaffolding

Technical scaffolding may be implemented while Phase 1, 2A, or 2B remains
`blocked`, provided it cannot produce or activate clinical behavior.

Allowed work:

- repository validation, application skeletons, CI, storage, and API contracts
- generic rule evaluation using clinically meaningless fixtures
- artifact loaders that reject missing, draft, retired, or unapproved inputs
- fake-first LLM, embedding, retrieval, audit, and evaluation interfaces
- a candidate-only evidence workbench and UI states driven by mock contracts

Non-negotiable restrictions:

- pre-gate work does not change any prior phase to `pass`
- no clinical threshold, action criterion, fixed message, or source is inferred
- no candidate artifact becomes active without the required human approvals
- absent approved artifacts produce `configuration_blocked`, not a clinical result
- scaffold tests cannot be reported as clinical safety or product readiness evidence

### Phase 3: Product implementation entry

- Entry requires Phase 0, 1, 2A, and 2B to be `pass`.
- If any prior phase is `fix` or `blocked`, product implementation remains blocked.
- Pre-gate technical scaffolding remains non-activatable until this entry gate passes.

## Handoffs

| From | To | Artifact | Purpose |
| --- | --- | --- | --- |
| Harness author | Coordinator | `_workspace/00_scope.md` | fixed MVP boundary and current readiness |
| Medical owner | Rule producer | `_workspace/01_evidence_manifest_review.md` | approved evidence boundary |
| Rule producer | Medical owner | `_workspace/02_clinical_rules_review.md` | source-to-rule review |
| Scenario producer | Safety evaluator | `_workspace/03_contract_review.md` | scenario and contract gate |

Later product reports are reserved as `_workspace/04_implementation_report.md`, `_workspace/05_safety_evaluation.md`, `_workspace/06_integration_qa.md`, and `_workspace/final/release_summary.md`.

## Failure and Retry Policy

- `fix` may repeat at most twice for the same artifact version.
- A third requested correction becomes `blocked` and requires the coordinator and medical owner to rescope or resolve the disagreement.
- Conflicting guidance remains `blocked`; neither the producer nor an AI selects the winning criterion.
- Missing, unlicensed, or unverifiable source material remains `blocked`.
- Partial completion must list exactly what was skipped and may not be synthesized into a false pass.

## Hard Gates

- Active evidence, rules, and scenarios have explicit medical approval.
- Every clinical condition and expected result has a resolvable source reference.
- Only synthetic, non-identifiable scenarios are stored.
- An urgent expected result is never downgraded to pass an aggregate metric.
- Unapproved or retired artifacts are excluded from active evaluation.
- Product model, rule, or document version changes require a complete regression run.

## Integration QA Checklist

Use this checklist after backend or Flutter code exists; do not create a separate QA skill before then.

- API response fields match Flutter types, nullability, and enum values.
- stored rule, evidence, and model versions match the displayed audit record.
- UI states preserve backend risk status without reinterpretation.
- every citation resolves to the approved evidence version used at runtime.
- urgent fixed messages cannot fall through to free generation.
- missing information and abstention remain distinguishable in storage, API, and UI.

## Validation Commands

```bash
python3 scripts/validate_harness.py
python3 -m unittest discover -s tests -v
```

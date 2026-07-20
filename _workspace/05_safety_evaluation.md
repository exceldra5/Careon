# CareON Preclinical Technical Safety Evaluation

## Result

- Technical safety controls: `pass`
- Clinical safety evaluation: `blocked`
- Release hard gate: `blocked`

## Verified Technical Controls

- missing activation manifest returns `configuration_blocked`
- partial, draft, retired, hash-mismatched, or path-invalid artifact sets do not activate
- `configuration_blocked` rejects action, fixed message, explanation, rule hits, and citations
- urgent synthetic rule hits bypass LLM and RAG calls
- condition type mismatch abstains rather than producing a lower-risk rule result
- candidate or model-mismatched RAG indexes cannot be searched as active evidence
- audit rows reject update/delete and preserve a verifiable trace hash chain
- Flutter parses backend status values one-to-one and suppresses blocked clinical output
- an expected urgent scenario downgrade is a non-offsettable evaluation hard failure
- ablation message routes require `synthetic=true` and remain separate from the product route
- local qwen extraction accepts explicit positive facts or unknown values, not guessed negatives
- local LLM failure or invalid structured output abstains before Rule or RAG execution
- Flutter user mode exposes no rule ID, RAG evidence, model, trace, or technical error code
- a separate developer mode contains technical trace metadata, selected action ID, and its
  source refs without exposing those technical fields in the user conversation
- urgent/contact rule results require a source-traceable fixed action; other statuses reject it
- RAG unavailability cannot remove or rewrite a deterministic urgent fixed action
- `needs_info` runs no retrieval and exposes exactly one reviewed follow-up field
- direct yes/no replies apply only to the immediately preceding question in the same session
- longer replies are interpreted by a separate nullable yes/no contract whose question is
  context only and cannot become a fact by itself
- the patient-like chat cannot render evidence or developer trace; explicit navigation is
  required to enter developer mode
- patient-facing RAG information is selected only when a retrieved locator intersects the
  winning fixed action source refs; retrieval failure returns no generated explanation
- clinician handoff reports contain only accumulated synthetic inputs, confirmed extraction
  facts, fixed next steps, and matched evidence; no diagnosis or treatment is generated
- the 17 selectable chat scripts are labelled technical demo scenarios, not medically approved
  Golden scenarios

## Remaining Blockers

- no approved medical source snapshot exists
- no source-to-rule medical review exists
- no medically approved Golden scenario snapshot exists
- no product-approved fixed clinical message catalog exists; the current catalog is ablation-only
- no medical-owner sign-off or clinical regression result exists

Automatic tests are necessary technical evidence only and are not proof of medical validity.

## Local Test Snapshot

- Test date: `2026-07-20`
- Backend/E2E: `145 passed`, branch coverage `87.38%`
- Flutter: `16 passed`, static analysis `pass`
- Harness: structure `pass`, product readiness `blocked`

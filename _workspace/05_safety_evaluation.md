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
- rules contradicted by known facts are pruned before missing fields are collected
- unsupported, negative, and unresolved follow-up inputs terminate without repeated questions
- candidate and excluded rule IDs are exposed only in developer mode
- direct yes/no replies apply only to the immediately preceding question in the same session
- longer replies are interpreted by a separate nullable yes/no contract whose question is
  context only and cannot become a fact by itself
- the patient-like chat cannot render evidence or developer trace; explicit navigation is
  required to enter developer mode
- patient-facing RAG information is selected only when a retrieved locator intersects the
  winning fixed action source refs; retrieval failure returns no generated explanation
- clinician handoff reports contain only accumulated synthetic inputs, confirmed extraction
  facts, fixed next steps, and matched evidence; no diagnosis or treatment is generated
- respiratory, bleeding, gastrointestinal, palpitation, fatigue, and transplant-related PGHD
  can be recorded without being routed to the fever Rule Engine or fever RAG corpus
- small-model over-mapping of respiratory symptoms into a fever rule field is cleared unless
  the source message contains an explicit fever-domain expression
- a later approved fever rule result preserves previously captured non-fever PGHD in the
  clinician handoff conversation and confirmed-fact summary
- the 15 multi-PGHD scripts and 19 fever/infection language-regression scripts are labelled
  technical demo scenarios, not medically approved Golden scenarios

## Remaining Blockers

- no approved medical source snapshot exists
- no source-to-rule medical review exists
- no medically approved Golden scenario snapshot exists
- no product-approved fixed clinical message catalog exists; the current catalog is ablation-only
- no medical-owner sign-off or clinical regression result exists

Automatic tests are necessary technical evidence only and are not proof of medical validity.

## Local Test Snapshot

- Test date: `2026-07-21`
- Backend/E2E: `210 passed`, total coverage `88.51%`
- Flutter: `43 passed`, static analysis `pass`
- Focused local Ollama evaluation: CareON safety-control variant `6/6 overall exact`,
  high-risk misses `0`, invalid actions `0`; this is a six-case finite-conversation check,
  not a full 34-case rerun
- Local Ollama smoke: respiratory-only `abstain` with no retrieval; fatigue then fever preserves
  `피로도 7/10` in an urgent handoff with grounded fever/infection retrieval
- Harness: structure `pass`, product readiness `blocked`

## Five-Configuration Component Evaluation

- Evaluation date: `2026-07-21`
- Input: 34 de-identified virtual scenarios from `multi-pghd-v0.2-ablation`
- Snapshot hash: `96261b6b8516d7a5b36a7315a8346eb41aa51e2af3121801f75716c243544ff5`
- Shared model: `qwen3.5:4b`
- Variants: LLM only, LLM+RAG, LLM+Rule, LLM+Rule+RAG, and CareON full
- Adding Rule Engine reduced the end-to-end high-risk gap from 14 to 2 cases.
- Adding Rule-scoped RAG raised source locator recall from the unscoped RAG baseline's
  33.8% to 94.1% without changing the Rule decision.
- The two remaining Rule-baseline misses were multi-turn fever/neutropenia replies;
  CareON's pending-question state resolved both, producing zero high-risk misses.
- CareON full: extraction, Rule status, locator recall, and report preservation `100%`;
  invalid actions `0`; hard-gate failures `0`; result `technical_pass`.
- Latency is not a comparison metric because structured model calls are memoized across variants.
- Result: `pass` for the technical component comparison; clinical and release gates remain `blocked`.
- Evidence: `data/ablation/results/multi-pghd-ollama-component-full-v0.2.json`

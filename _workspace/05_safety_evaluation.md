# CareON Preclinical Technical Safety Evaluation

## Result

- Technical safety controls: `pass`
- Fever/infection ablation clinical review: `conditional_pass`
- Other-domain and product clinical safety evaluation: `blocked`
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
- fever screening applies the reviewed single 38.3°C threshold or 38.0°C for at least one hour
- subjective temperature elevation asks for a measured temperature instead of confirming fever
- persistent or worsening fever triggers immediate re-evaluation without a 2-to-3-day wait
- recent ANC is used only with a supported unit and a date guaranteed to be inside the 72-hour
  window; older or ambiguous values do not become a current neutropenia fact
- the reviewed infection-sign examples and fixed immediate-contact wording are preserved in the
  extraction contract, fixed action, RAG explanation, and clinician handoff

## Remaining Blockers

- the fever/infection review is ablation-only and does not activate the product runtime
- source snapshots and redistribution permissions required for a public clinical product remain incomplete
- no medically approved Golden scenario snapshot exists
- no product-approved fixed clinical message catalog exists; the reviewed catalog is ablation-only
- respiratory, bleeding, gastrointestinal, fatigue, and other domains still lack equivalent
  rule/action/scenario clinical review

Automatic tests are necessary technical evidence only and are not proof of medical validity.

## Local Test Snapshot

- Test date: `2026-07-21`
- Backend/E2E: `224 passed`, total coverage `88.41%`
- Flutter: `50 passed`, static analysis `pass`
- Focused local Ollama evaluation: CareON safety-control variant `6/6 overall exact`,
  high-risk misses `0`, invalid actions `0`; this is a six-case finite-conversation check,
  not a full 34-case rerun
- Local Ollama smoke: `39.0°C + 항암치료 관련 호중구감소` 입력이 v0.2 Rule을 거쳐
  즉시 평가 고정 조치, 승인된 환자 설명, grounded RAG와 의료진 전달용 요약을 생성함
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

## Grounded Self-care Contract Extension

- Evaluation date: `2026-07-21`
- Technical status: `pass`
- Clinical activation status: `blocked`
- `self_care` is now an allowed deterministic Rule Engine result, but it must have a
  source-linked fixed action with `routine` urgency.
- A `self_care` response is emitted only when retrieval is `grounded` and at least one approved
  patient-information item matches the winning rule's allowed source references.
- Missing retrieval, unavailable retrieval, or missing approved patient information converts the
  result to `abstain` with no self-care action.
- If a higher-risk candidate rule is still missing required information, the engine asks for that
  information instead of returning a lower-risk `self_care` hit.
- Urgent and clinician-contact actions retain their existing rule-first behavior when RAG is
  unavailable, and only those statuses generate a clinician handoff report.
- Flutter renders grounded self-care as a calm response card, shows the evidence-linked patient
  information, and keeps the same conversation open for additional symptoms.
- Flutter limits each API request to 45 seconds. A stalled backend therefore releases the loading
  state, restores the input control, and shows a retryable timeout message instead of spinning
  indefinitely.
- No fatigue score, gastrointestinal severity, or other medical threshold was added to the active
  artifact set. Actual patient guidance remains blocked until a medical reviewer approves the
  domain rule, fixed wording, evidence locator, and Golden scenarios.
- Verification: backend/E2E `224 passed`, coverage `88.41%`; Flutter `50 passed`, static analysis
  `pass`; release web build `pass`; harness structure `pass`, product readiness `blocked`.

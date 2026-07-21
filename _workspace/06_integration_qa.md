# CareON Preclinical Integration QA

## Status

- Backend/Flutter technical contract: `pass`
- Product integration readiness: `blocked`

## Contract Checks

- API and Flutter share the exact six decision status wire values.
- Session messages and audit events preserve the same trace ID.
- Runtime artifact versions are attached to decision audit events.
- Citation fields preserve document ID, version, locator, and chunk ID.
- local Flutter origins are allowlisted without wildcard CORS.
- invalid input and missing sessions use safe error envelopes without internal paths.
- `needs_info`, `abstain`, and `configuration_blocked` remain distinct.
- the default app has no configured clinical processor or active artifact set.
- the explicit local ablation mode connects qwen extraction, deterministic rules, and candidate RAG.
- the Flutter chat uses only the synthetic ablation routes, reuses one session, and preserves turns.
- `needs_info` returns one typed follow-up question and skips retrieval until the accumulated
  facts support a decision.
- known-false Rule branches cannot contribute missing fields or open unrelated follow-up paths.
- unsupported input and unresolved answers end as abstention without repeating a pending field.
- user mode shows readable confirmed facts and a rule-selected fixed `지금 해야 할 일` card.
- evidence, rule IDs, scores, model/artifact versions, trace IDs, and technical error codes are
  available only after explicit navigation to the separate developer mode.
- candidate/excluded Rule IDs and the finite conversation-policy version are developer-only.
- the fixed action catalog is validated against the winning Rule status and manifest locators;
  RAG supplies supporting retrieval results but never composes the action.
- RAG-derived fever/infection patient information is fixed Korean text approved for ablation and
  selected only by an actual matching locator; source ref, document title, and locator remain
  attached to the API object.
- clinician-contact responses require an automatically assembled handoff report, which is stored
  in the same session response and can be viewed or copied from Flutter.
- the Flutter scenario picker provides 34 synthetic scripts and advances one user message at a
  time without changing the product activation boundary.
- Vector DB inspection is reachable from developer mode and not from the user conversation.
- the product message route still returns `configuration_blocked` while ablation execution is enabled.

## Boundary

The synthetic active fixture stack exists only under temporary test directories. It cannot
advance `_workspace/01_evidence_manifest_review.md`,
`_workspace/02_clinical_rules_review.md`, or `_workspace/03_contract_review.md` to `pass`.

The local E2E suite verified the urgent rule-first path, grounded candidate citation path,
audit hash-chain integrity, local CORS allowlist, and backend/Flutter enum parity.

The 2026-07-20 local smoke test additionally verified Korean synthetic input through
`qwen3.5:4b`, `fever-infection-v0.1-ablation`, and
`ollama/qwen3-embedding:0.6b:384`. The two-turn sequence `열이 39도예요` → `네`
preserved the extracted temperature and fever state, bound the affirmative answer to the
pending neutropenia question, then produced the expected rule hit and grounded retrieval.
The equivalent natural-language reply `호중구 감소가 있었어` passed the same live Ollama
path without repeating the pending question.
The resulting `urgent_evaluation` selected the fixed
`FN_URGENT_EVALUATION_ABLATION` action with `REC-1.1` and `REC-4.1` source refs
while candidate RAG independently returned five grounded matches.
It is reproducibility evidence for the prototype only, not clinical validation.

The 2026-07-21 finite-conversation check restarted the backend with reload enabled and
verified `conversation_policy=finite-rule-pruning-v0.1` plus a new `process_started_at`
value through `/health`. Live HTTP requests terminated unsupported headache, explicit fever
negation, and negative neutropenia without RAG or a repeated Rule follow-up. A focused six-case
Ollama comparison produced `6/6 overall exact`, zero high-risk misses, and zero invalid
actions for the CareON safety-control variant. The later Flutter UX revision preserves the
`out_of_scope` safety status but shows `추가 증상 확인`, asks for another observation, and
keeps the same session instead of presenting `문진 종료`. Technical Rule diagnostics remain
available only in developer mode. This focused check does not replace a full 34-case
evaluation snapshot.

The 2026-07-21 five-configuration full run subsequently evaluated the same immutable
34-case snapshot with LLM only, LLM+RAG, LLM+Rule, LLM+Rule+RAG, and CareON full.
The first four variants shared one cached single-pass extraction per scenario. Rule Engine
reduced the high-risk end-to-end gap from 14 to 2; Rule-scoped RAG reached 94.1% locator
recall; and the CareON longitudinal path resolved the two remaining multi-turn cases with
zero high-risk misses and zero hard-gate failures. The result file records applicable metrics
per variant so absent capabilities are not presented as accuracy scores. Latency is excluded
from comparison because of cross-variant memoization. This remains technical regression
evidence, not clinical validation.

The same Chrome session was verified with `두통이 있어` followed by `열이 39도예요`.
The first turn displayed the scoped redirection without Rule or RAG output, and the second
turn retained the conversation then requested the reviewed neutropenia field. No console
errors were observed.

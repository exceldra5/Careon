# CareON Pre-gate Technical Implementation Report

## Status

- Technical scaffold: `pass`
- Product Phase 3 entry: `blocked`
- Clinical readiness or release: `blocked`
- Scope: synthetic ablation artifacts only; no product clinical activation

이 보고서는 Phase 3 제품 구현 승인이 아니라 의료 승인 전 기술 scaffold의 구현
상태를 기록합니다.

## Implemented

- repository-local harness validator and separate readiness blockers
- Python/FastAPI/SQLAlchemy/SQLite backend bootstrap and 80% coverage gate
- Git-tracked private-path and secret-pattern safety check
- atomic runtime artifact gate for evidence, rules, and Golden scenarios
- strict synthetic-only API contracts with `configuration_blocked`
- deterministic rule engine with whitelisted operators and conservative precedence
- SQLite-level append-only audit events with per-trace hash chains
- fake-first structured LLM provider and explicit Ollama/external adapters
- candidate/active separated SQLite vector index and traceable RAG chunks
- metadata-only-safe Evidence Workbench for medical-review candidates
- fail-closed session, message, and audit API
- synthetic LLM → Rule → RAG decision processor
- Flutter Web shell with backend enum parity and blocked-state output suppression
- approved-scenario-only technical evaluation runner
- ephemeral backend/Flutter contract E2E fixture harness
- reviewer metadata 없이도 `-ablation` artifact만 허용하는 별도 Rule/RAG loader
- ASCO-IDSA·ELN locator에 연결된 발열·감염 ablation Rule Set 5개
- 각 Rule의 `fixed_message_id`와 source ref를 검증하는 ablation 고정 조치 카탈로그
- 외부 모델 없이 재현 가능한 hashing character n-gram embedding baseline
- candidate index만 검색하고 product RAG activation을 우회하지 않는 ablation pipeline
- local-only section 8개로 재생성 가능한 SQLite Vector DB 빌더와 검색 CLI
- synthetic 선언을 강제하는 Rule Engine 실행 CLI
- 로컬 Ollama `POST /api/embed` 기반 `qwen3-embedding:0.6b` provider
- remote endpoint 차단과 provider 장애 시 무자동 fallback 정책
- 영문·한국어 synthetic suite를 동일 snapshot으로 실행하는 ablation evaluator
- `Rule only`, `RAG only`, `Rule+RAG`별 pass rate와 case trace JSON report
- 합성 입력 전용 `POST /api/v1/ablation/sessions/.../messages` 실행 경로
- 로컬 `qwen3.5:4b` strict JSON 사실 추출과 `think: false` 실행 제한
- LLM이 추측한 `false`를 unknown으로 되돌리는 보수적 정규화
- SQLite에 합성 대화 턴을 보존하는 세션 단위 다회차 문진 상태
- 검토된 불리언 필드를 한 번에 하나씩 묻고 직전 yes/no 답을 누적하는 문진 처리기
- 알려진 조건과 충돌하는 Rule을 누락 필드 수집 전에 제거하는 유한 문진 정책
- 미지원 입력은 판단을 보류한 채 같은 세션에서 다른 증상을 요청하고, 발열·호중구감소
  부정과 불확실 후속 답변은 반복 없이 종료하는 상태 전이
- 자연어 후속 답변을 직전 질문 문맥에서만 보수적으로 해석하는 별도 구조화 계약
- 정보 부족 턴에서는 RAG를 건너뛰고 판정 가능한 턴에서 대화 문맥을 검색하는 흐름
- Flutter 사용자 화면의 환자형 채팅과 한글 `확인된 내용` 요약
- Rule Engine이 선택한 고정 조치를 `지금 해야 할 일`로 표시하는 사용자 행동 카드
- RAG 장애와 무관하게 긴급 고정 조치를 유지하는 rule-first 안전 경계
- Rule/RAG 근거, 모델, trace, 오류 코드와 Vector DB를 분리한 별도 개발자 모드
- 후보·제외 Rule, 문진 정책 버전과 backend 시작 시각을 확인하는 실행 진단 정보
- 새 대화 시작 시 사용자 대화와 개발자 응답 기록을 같이 초기화하는 UI
- 실제 검색 locator와 Rule source ref가 일치할 때만 한국어 검토 초안을 표시하는
  RAG 기반 환자 정보 계층
- 의료진 평가 상태에서 확인 사실, 누적 환자 입력, 고정 조치와 검색 근거를 Markdown으로
  조립하고 SQLite 응답에 보존하는 합성 보고서 파이프라인
- 앱에서 선택하고 턴별로 실행할 수 있는 34개 합성 채팅 시나리오

## Not Implemented or Activated

- real or inferred medical thresholds, units, criteria, or 제품 승인 emergency wording
- 제품 활성화용 approval metadata가 포함된 evidence, rules, Golden scenarios
- active production vector index or real clinical corpus
- real-patient data, authentication, deployment, EMR, or wearable integration
- clinical validation, medical-device evidence, or release approval

## Verification

Run from the repository root after activating `.venv`:

```sh
python scripts/run_quality_gates.py
cd frontend
flutter build web --release
```

발열·감염 ablation은 다음 문서를 기준으로 실행한다.

```sh
.venv/bin/python scripts/evaluate_ablation_rules.py \
  data/ablation/synthetic-observations/fever-neutropenia.json
.venv/bin/python scripts/build_ablation_rag.py \
  --query "fever recurrence after a period of defervescence new signs infection"
.venv/bin/python scripts/run_ablation_evaluation.py \
  --suite data/ablation/cases/fever-infection-en-v0.1.json \
  --provider hashing
.venv/bin/python scripts/run_ablation_evaluation.py \
  --suite data/ablation/cases/fever-infection-ko-v0.1.json \
  --provider ollama \
  --model qwen3-embedding:0.6b \
  --dimensions 384 \
  --output data/ablation/results/fever-infection-ko-qwen3-embedding-0.6b-v0.1.json
```

The expected harness result is structural `pass` plus product readiness `blocked`.

Final local result:

- Backend, harness, script, and E2E tests: `182 passed`
- Backend branch coverage: `87.65%`
- Ruff lint and format: `pass`
- Repository safety scan: `pass`
- Harness structure: `pass`
- Product readiness: `blocked` as intended
- Local ablation index: `8 chunks`, deterministic SHA-256
  `161c3a47546da62be6138d5e34061208f781f54fcf5b087b196e2919352cd0bc`
- English hashing ablation: Rule `5/5`, RAG `5/5`, combined `5/5`
- Korean hashing ablation: Rule `3/3`, RAG `0/3`, combined `0/3` (`fix` baseline)
- Korean `qwen3-embedding:0.6b` ablation: Rule `3/3`, RAG `3/3`, combined `3/3`
  (`technical_pass`; synthetic 3-case suite only)
- Product readiness: 위 ablation 결과와 무관하게 `blocked` 유지
- Flutter gates: static analysis `pass`, widget/model tests `18 passed`
- Flutter Web release build: `pass`
- Local `qwen3.5:4b` finite-conversation focused evaluation: CareON safety-control
  variant `6/6 overall exact`, high-risk misses `0`, invalid actions `0`; the six cases
  cover urgent fever branches plus unsupported, explicit-negative, rule-negative, and
  unresolved-answer terminal paths. This is not a full 34-case rerun.
- Local `qwen3.5:4b` full-pipeline smoke test:
  - 1턴 `열이 39도예요` → `needs_info`, Rule hit 없음, RAG `not_run`,
    호중구 감소 여부 추가 질문
  - 2턴 `네` → 이전 39℃·발열 정보와 답변 누적,
    `FN_FEVER_NEUTROPENIA_EVALUATION`, RAG `grounded` 5건
  - 자연어 2턴 `호중구 감소가 있었어`도 같은 질문 문맥에서 `true`로 구조화되어
    동일 Rule hit, `FN_URGENT_EVALUATION_ABLATION` 고정 조치와 RAG `grounded`
    5건 확인
  - 실제 Rule source와 일치하는 한국어 환자 정보 2건 및 누적 2턴·확인 사실·근거를
    포함한 `의료진 전달용 합성 요약` 자동 생성 확인

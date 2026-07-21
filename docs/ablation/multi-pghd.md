# 다중 PGHD 안전 통제 Ablation 가이드

이 문서는 CareON의 다중 PGHD 합성 데모 범위, 데이터 위치, 로컬 실행법과 평가
결과를 설명한다. 이 구현은 임상 서비스가 아니라 구성요소의 기여도를 확인하는
기술 ablation이다. `technical_pass`는 임상 유효성이나 제품 출시 승인을 뜻하지
않으며, 제품 runtime gate는 계속 `blocked` 상태다.

## 구현된 흐름

```text
합성 환자 메시지
  → Ollama 구조화 추출
  → 원문 기반 과잉 추출 제거·명시 사실 복구
  → 세션별 PGHD와 시간축 누적
  → 필수정보 확인과 한 번에 하나의 추가 문진
  → 검토된 결정론적 Rule Engine
  → 선택 Rule의 source ref로 제한한 Vector DB 검색
  → 검토된 고정 행동과 locator가 일치하는 환자 정보
  → 의료진 전달용 합성 보고서
```

LLM은 자연어에서 명시된 사실을 구조화한다. 위험 상태, 행동, 환자 안내는 LLM이
자유 생성하지 않고 검토된 Rule과 고정 카탈로그가 결정한다. Vector DB 장애나 근거
검색 실패가 이미 성립한 고위험 Rule을 낮추거나 제거하지 않는다.

## 단일 원본과 저장 위치

| 산출물 | 경로 |
|---|---|
| 34개 합성 시나리오와 합성 프로파일 | `data/ablation/scenarios/multi-pghd-v0.2.json` |
| Flutter 시나리오 API | `GET /api/v1/ablation/scenarios` |
| 다중 PGHD manifest | `data/evidence/manifest/ablation/multi-pghd-v0.1.json` |
| 재배포 가능한 검토 section | `data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json` |
| 재배포 보류 로컬 corpus | `data/evidence/pending-permission/2026-07-19/ablation/multi-pghd-sections-v0.1.json` |
| 로컬 Vector DB | `data/vector-db/local-ablation/multi-pghd-v0.2.sqlite3` |
| 다섯 구성 전체 Ollama 결과 | `data/ablation/results/multi-pghd-ollama-component-full-v0.2.json` |
| 다섯 구성 smoke 결과 | `data/ablation/results/multi-pghd-ollama-component-smoke-v0.2.json` |

Flutter는 시나리오를 자체 복사하지 않고 backend의 버전·snapshot hash가 있는 JSON을
읽는다. 평가기도 같은 파일을 사용하므로 UI 데모와 자동 평가가 서로 다른 문장을
사용하지 않는다. 시나리오의 프로파일은 나이, ELN 위험군, MRD, 이식 여부, 중심정맥관,
최근 검사일, ANC·platelet 단위, 퇴원일과 다음 외래일을 포함한 완전한 합성 데이터다.
합성 프로파일에는 치료팀이 명시한 `neutropenia_from_cancer_therapy` boolean도
포함한다. 이 값이 없을 때만 단위가 명확하고 날짜 기준으로 72시간 이내임을 보장할 수
있는 ANC를 사용한다. ANC가 500/µL 미만이거나, 500~1000/µL이면서 48시간 이내
500/µL 미만 감소 예상이 명시된 경우에만 호중구감소 문맥을 적용한다.

Flutter Web은 이 합성 프로파일을 첫 실행 시 병원 내원 기록 형태로 브라우저 로컬
캐시에 등록한다. 사용자는 `내 기록` 화면의 `병원 기록` 탭에서 저장된 합성 내원 기록을
확인하고 새 채팅에 사용할 기록을 선택할 수 있다. 선택된 프로파일은 세션 생성 시
백엔드 SQLite에 고정되며 응답의 `profile_context`, RAG 검색 query와 합성 보고서에
연결된다. 과거 기록의 수치나 일반 정보는 현재 PGHD를 자동 확정하거나 Rule 입력값으로
변환하지 않는다.
예외적으로 명시된 호중구 감소 boolean 또는 위 조건을 만족한 최근 ANC는 발열 입력이
있는 턴에서만 Rule 문맥으로 적용하고 `profile_context.applied_fields`에 출처를 남긴다.
오래됐거나 단위가 불명확한 수치는 현재 상태로 간주하지 않는다.

## 지원 경계

| PGHD 영역 | 구조화 기록 | Rule Engine | RAG 환자 정보 | 단독 입력 처리 |
|---|---:|---:|---:|---|
| 체온·발열·감염 | 예 | 예 | 예 | 검토된 Rule 또는 추가 문진 |
| 호흡곤란·기침 | 예 | 아니요 | 아니요 | 기록 후 보류 |
| 출혈 | 예 | 아니요 | 아니요 | 기록 후 보류 |
| 설사·구토·구역 | 예 | 아니요 | 아니요 | 기록 후 보류 |
| 가슴 두근거림 | 예 | 아니요 | 아니요 | 기록 후 보류 |
| 피로도 0~10 | 예 | 아니요 | 아니요 | 기록 후 보류 |
| 이식 후 구강·피부 증상 | 예 | 아니요 | 아니요 | 기록 후 보류 |

비발열 PGHD만 입력되면 원문과 구조화 값을 시간축에 남기고
`clinical_domain_not_configured`로 보류한다. 이때 관련 없는 발열 문진, 발열 Rule,
Vector DB 검색과 임상 행동 생성을 실행하지 않는다. 범위 밖 입력은 `out_of_scope`로
의료 판단을 보류하되, 사용자 대화는 닫지 않고 같은 세션에서 함께 나타난 다른
증상이나 변화를 입력하도록 요청한다. 알려진 답과 충돌하는 Rule은 누락 필드를
모으기 전에 제외하며 현재 입력과 연결된 Rule 후보의 필드만 질문한다. 모호한 후속
답변은 같은 질문을 반복하지 않고 `follow_up_unresolved`로 보류한다. 발열과 비발열
PGHD가 함께 있으면 검토된 발열 Rule만 판정하며, 비발열
사실도 보고서에 그대로 보존한다.

호흡기와 출혈은 ELN locator, 피로는 재배포 가능한 Granroth 근거 구간을 manifest와
candidate corpus에 등록했지만, 검토된 조건·긴급도·고정 행동 연결이 없으므로 Rule/RAG
활성화에는 사용하지 않는다. 정확한 임상 행동을 자료에서 임의로 추론하지 않은 결과다.

## 시나리오 구성

34개 시나리오는 다음 두 그룹으로 구분된다.

- `multi_pghd` 15개: 발열, 호흡기, 여러 출혈·위장관 증상, 심계항진, 피로도,
  조혈모세포이식 후 구강·피부 증상, 혼합 입력과 여러 날짜의 누적 시간축
- `fever_infection_regression` 19개: 구어체, 다회전 문진, 긍정·부정·불확실 응답,
  발열 부정의 즉시 종료와 미지원 두통의 동일 세션 재입력 유도, 영어·혼합 언어,
  숫자 체온, 프롬프트
  인젝션과 범위 밖 입력

각 시나리오는 기대 추출값, 상태, Rule ID, source ref, 추가 문진 필드, 검색 상태와
보고서 생성 여부를 선언한다. 이는 합성 기술 oracle이며 의료 승인을 받은 독립 Golden
test set이 아니다.

## Vector DB 생성과 확인

재배포 보류 corpus는 Git에 포함되지 않으므로 로컬 전달본을 위 경로에 먼저 둔다.
Ollama embedding으로 candidate index를 생성한다.

```sh
ollama pull qwen3-embedding:0.6b

.venv/bin/python scripts/build_ablation_rag.py \
  --provider ollama \
  --model qwen3-embedding:0.6b \
  --dimensions 384 \
  --query "외래 치료 중 열이 내렸다가 다시 발열이 발생한 경우"
```

기본 index ID는 `CAREON_MULTI_PGHD_V01_ABLATION`, index version은
`multi-pghd-v0.2-ablation`이다. 각 chunk는 문서 ID·판본·원문 checksum·locator·임상
영역·연결 Rule·chunk hash·검토 상태를 보존한다. index version이 runtime 기대값과
다르면 inspector는 검색하지 않고 `configuration_blocked`로 실패한다.

원본 embedding 배열 없이 metadata와 근거를 읽는다.

```sh
.venv/bin/python scripts/inspect_vector_db.py --format markdown
.venv/bin/python scripts/inspect_vector_db.py \
  --query "고열과 항암치료 관련 호중구 감소" \
  --format json
```

Flutter의 별도 개발자 모드에서는 임상 영역·문서·locator·연결 Rule·검색 점수와
candidate/ablation 상태를 확인할 수 있다. 사용자 채팅에는 Rule ID, locator, score,
모델명, trace ID와 내부 보류 코드를 표시하지 않는다.

## 채팅 데모 실행

```sh
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b

CAREON_ABLATION_DEMO_ENABLED=true \
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
CAREON_ABLATION_LLM_MODEL=qwen3.5:4b \
uvicorn careon.api.app:create_default_app --factory --reload
```

다른 터미널에서 실행한다.

```sh
cd frontend
flutter run -d chrome --web-port 3000
```

코드 변경 후 이전 질문 흐름이 남아 있으면 backend를 `--reload`로 재시작하고
Flutter의 `새 대화 시작`을 누른다. 다음 명령의 `process_started_at`으로 실행 시각을,
`conversation_policy`로 유한 문진 정책 버전을 확인할 수 있다.

```sh
curl http://127.0.0.1:8000/health
```

사용자 화면에는 자연스러운 채팅, 확인된 PGHD, 추가 질문, 지금 해야 할 일, 근거에서
확인한 쉬운 정보와 보고서 버튼만 표시한다. `contact_clinician` 또는
`urgent_evaluation`에서는 합성 프로파일, 시간축 PGHD, 명시 수치, 원문, 위험 이력,
Rule, 고정 행동, 근거 locator와 artifact 버전을 결정론적으로 조립한 Markdown
보고서를 생성해 SQLite 세션에 저장한다. 진단명·처방·새로운 의료 행동은 생성하지
않는다.

## 다섯 구성 비교 평가

같은 시나리오 snapshot으로 다음을 비교한다.

1. `llm_only`
2. `llm_rag`
3. `llm_rule`
4. `llm_rule_rag`
5. `llm_rule_rag_safety_control`

앞의 네 구성은 시나리오별 단일-pass LLM 구조화 결과를 공유한다. 따라서 Rule Engine과
RAG를 추가했을 때의 증분 효과를 비교할 수 있다. CareON 전체는 실제 앱과 같은 턴별
구조화, pending-question 상태, 명시 사실 정규화, 안전 통제와 보고서를 포함한다. CareON의
차이는 전체 런타임 경로의 결합 효과이며 단일 구성요소 효과로 해석하지 않는다.

빠른 4개 smoke와 전체 34개 실행 명령은 다음과 같다.

```sh
.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --smoke \
  --output data/ablation/results/multi-pghd-ollama-component-smoke-v0.2.json

.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --output data/ablation/results/multi-pghd-ollama-component-full-v0.2.json
```

2026-07-21에 동일한 34개 snapshot과 `qwen3.5:4b`로 실행한 결과는 다음과 같다.
`해당 없음`은 그 구성이 해당 기능을 구현하지 않아 성능 지표로 해석하지 않는다는 뜻이다.

| 구성 | 구조화 exact | Rule 상태 exact | locator recall | 고위험 대응 공백 | 보고서 보존 |
|---|---:|---:|---:|---:|---:|
| LLM only | 91.2% | 해당 없음 | 해당 없음 | 14¹ | 해당 없음 |
| LLM + RAG | 91.2% | 해당 없음 | 33.8% | 14¹ | 해당 없음 |
| LLM + Rule Engine | 91.2% | 85.3% | 해당 없음 | 2 | 해당 없음 |
| LLM + Rule Engine + RAG | 91.2% | 85.3% | 94.1% | 2 | 해당 없음 |
| CareON 안전 통제 | 100% | 100% | 100% | 0 | 100% |

1. Rule과 행동 생성 기능이 없는 비교군의 end-to-end 기능 공백이며 판정 정확도가 아니다.

Rule Engine은 고위험 대응 공백을 14건에서 2건으로 줄였다. 남은 2건은 첫 턴의 발열과
다음 턴의 호중구 감소 답변을 결합해야 하는 사례다. CareON의 pending-question 상태가
두 답변을 결합해 공백을 0건으로 줄였다. Rule-scoped RAG는 locator recall을 무제한
`LLM + RAG`의 33.8%에서 94.1%로 높였지만 행동을 변경하지 않았다.

CareON 안전 통제 변형은 잘못된 행동과 hard gate 실패 없이 `technical_pass`였다.
실행 중 구조화 생성이 구성 간 memoize되므로 latency는 비교 지표가 아니다. 구성별로
결과 JSON의 `applicable_metrics`에 포함된 지표만 해석한다. 상세 실험 설계와 증분 분석은
[다섯 구성 비교 분석](component-comparison-v0.2.md)을 참고한다. 이 결과는 환자 안전성,
임상 일반화 성능이나 실제 서비스 준비 완료를 입증하지 않는다.

## 다음 임상 작업

호흡기·출혈·위장관·심계항진·피로·이식 후 증상을 행동 안내와 RAG에 연결하려면
영역별로 다음 산출물을 별도 검토해야 한다.

1. 재배포·사용 범위가 확인된 근거 manifest와 정확한 locator
2. locator를 참조하는 draft Rule Set
3. Rule이 선택할 고정 행동·환자 설명 문구
4. 긴급도와 반례를 포함한 Golden scenario 및 의료 검토 결과

검토 전에는 해당 영역을 발열·감염 Rule이나 근거에 억지로 연결하지 않는다.

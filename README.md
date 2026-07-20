# CareON

AML 퇴원 환자의 환자 생성 건강 데이터(PGHD)를 구조화하고, 승인된 임상 규칙과 근거 문서를 바탕으로 안전한 행동 안내를 제공하기 위한 의료 AI 프로토타입입니다.

> CareON은 진단이나 치료를 제공하는 시스템이 아닙니다. 현재 저장소는 실제 임상 사용이 아닌 공모전용 안전 통제 프로토타입을 개발하고 있습니다.

## 프로젝트 배경

AML 환자는 퇴원 후에도 감염, 발열성 호중구감소증, 출혈 등 중대한 합병증 위험이 지속될 수 있습니다. 그러나 외래 진료 사이에 발생한 증상은 환자와 보호자가 먼저 인지해야 하며, 범용 LLM의 근거 없는 안내나 과신은 오히려 의료진 평가를 지연시킬 위험이 있습니다.

CareON은 LLM을 단독 판단자로 사용하지 않습니다. 자연어 처리, 결정론적 임상 규칙, 승인 문서 검색과 답변 보류를 분리하여 안전성과 추적 가능성을 확보하는 것을 목표로 합니다.

## 핵심 접근

```text
환자 입력
  -> 자유서술 증상 구조화
  -> 필수정보 확인 및 추가 문진
  -> 승인된 Rule Engine으로 위험 단계 판정
  -> 긴급 상황이면 고정 안전 안내
  -> 비응급 상황이면 승인 문서 RAG
  -> 근거가 충분하면 제한된 설명 생성
  -> 정보 또는 근거가 부족하면 답변 보류
  -> 판단 과정과 출처를 감사 로그에 기록
```

시스템은 다음 원칙을 따릅니다.

- LLM은 언어 구조화와 설명만 담당합니다.
- 위험 단계와 권장 행동은 승인된 규칙이 결정합니다.
- 긴급 상황에서는 자유 생성 답변을 사용하지 않습니다.
- 승인되지 않은 문서와 구버전 문서는 검색하지 않습니다.
- 필수정보 또는 근거가 부족하면 추가 문진하거나 답변을 보류합니다.
- 입력, 적용 규칙, 검색 근거와 최종 출력을 같은 trace ID로 추적합니다.

## MVP 범위

첫 번째 MVP는 발열·감염의 검토된 안전 규칙을 중심으로, 여러 PGHD를 같은
대화와 시간축에서 수집하는 범위까지 구현합니다.

- 비식별 합성 환자 프로파일과 34개 합성 대화 시나리오
- 한국어 자유서술 증상 구조화
- 근거 locator에 연결된 발열·감염 결정론적 Rule Engine
- 로컬 Ollama LLM과 다중 PGHD candidate Vector DB
- 추가 문진, 의료진 연락, 긴급 평가와 답변 보류 상태
- 시간축 PGHD, 근거, 버전, 감사 로그를 포함한 의료진 전달용 합성 보고서
- Flutter Web 기반 환자 화면
- LLM 단독, LLM+RAG, CareON 비교 평가

호흡기·출혈·위장관·심계항진·피로·이식 후 증상은 현재 구조화 기록만 지원합니다.
검토된 행동 문구와 Rule 연결이 없는 이 영역은 임상 판단이나 RAG를 실행하지 않고
`clinical_domain_not_configured`로 보류합니다. 실제 환자 데이터, 진단·처방,
EMR·웨어러블 연동과 실제 임상 사용은 MVP 범위에 포함하지 않습니다.

## 현재 개발 상태

현재는 합성 데이터 기반 ablation 기술 검증 단계입니다. 임상 근거·규칙·평가
시나리오의 승인 과정을 강제하는 meta-harness와, 로컬에서 재현 가능한 backend,
Flutter Web 및 비교 평가 파이프라인을 구축했습니다.

- 단계별 `pass / fix / blocked` handoff와 runtime artifact gate
- 결정론적 Rule Engine, append-only 감사 저장과 fail-closed 세션 API
- fake-first LLM, candidate/active RAG와 Evidence Workbench
- 34개 단일 원본 시나리오를 불러오는 Flutter Web 채팅 화면과 별도 개발자 모드
- 다중 PGHD 구조화·시간축 누적과 발열·감염 안전 통제 파이프라인
- 의료진 전달용 합성 보고서와 로컬 Vector DB 검토 화면
- 실제 Ollama 기반 3개 변형 비교 평가와 합성 E2E fixture

2026-07-20에 저장한 기존 32개 Ollama 스냅샷에서 CareON 안전 통제 변형은
구조화·규칙·근거 locator·추가 문진·보고서 지표를 모두 통과했고 고위험 누락과
잘못된 행동 생성은 각각 0건이었습니다. 현재 suite는 유한 종료 시나리오 2개를
추가한 34개이며, 기존 결과와 구분합니다. 이 결과는 합성 suite에 대한
`technical_pass`일 뿐이며 제품 readiness는 의도적으로 `blocked`입니다. 자세한
범위와 재현법은
[다중 PGHD ablation 가이드](docs/ablation/multi-pghd.md)를 참고합니다.

## 저장소 구성

```text
.agents/skills/               repo-local workflow skill
docs/
  careon_기획서.md             프로젝트 기획서
  careon_구현_및_하네스_계획.md 구현 및 검증 계획
  harness/careon/             schema, template, team spec
data/                         공유 근거자료, 추출값, RAG와 Vector DB 산출물
  ablation/scenarios/         Flutter와 평가 도구가 공유하는 합성 시나리오
  ablation/results/           버전이 고정된 기술 비교 결과
_workspace/                   단계별 검토 및 handoff
tests/harness/                하네스 검증 테스트
```

## 안전 및 데이터 정책

- 실제 이름, 생년월일, 병원번호와 연락처를 저장하지 않습니다.
- 실제 사례를 그대로 옮기지 않고 완전한 가상 시나리오만 사용합니다.
- 공식 원문·추출값·Vector DB는 `data/`에서 공유하되, public 재배포 권한이 확인되지 않은 자료는 Git에 올리지 않습니다.
- API key, 비밀번호와 접속 토큰을 저장소에 기록하지 않습니다.
- AI가 작성한 임상 규칙은 반드시 의료 담당자가 원문과 대조하고 승인해야 합니다.
- 자동 검증은 형식과 참조 무결성을 확인하며 의학적 타당성을 대신하지 않습니다.

## 문서

- [프로젝트 기획서](docs/careon_기획서.md)
- [구현 및 하네스 계획](docs/careon_구현_및_하네스_계획.md)
- [공유 데이터 구조](data/README.md)
- [다중 PGHD ablation 실행 가이드](docs/ablation/multi-pghd.md)
- [하네스 팀 명세](docs/harness/careon/team-spec.md)
- [현재 작업 범위](_workspace/00_scope.md)

## 로컬 개발

Python 3.12 이상이 필요합니다. macOS에서는 다음 명령으로 격리된 개발 환경을
만들고 전체 품질 게이트를 실행할 수 있습니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python scripts/run_quality_gates.py
```

임상 승인 자료가 준비되기 전에는 하네스 구조가 통과하더라도
`Product readiness: blocked`가 표시되는 것이 정상입니다.

로컬 API는 다음 명령으로 실행합니다.

```sh
uvicorn careon.api.app:create_default_app --factory --reload
```

기본 endpoint는 `GET /health`, `POST /api/v1/sessions`,
`POST /api/v1/sessions/{session_id}/messages`,
`GET /api/v1/sessions/{session_id}/audit`입니다. 승인된 runtime artifact가 없으면
메시지 endpoint는 임상 처리기를 호출하지 않고 `configuration_blocked`를
반환하는 것이 정상입니다.

별도 터미널에서 Flutter Web shell을 실행할 수 있습니다.

```sh
cd frontend
flutter run -d chrome --web-port 3000
```

API 주소를 바꾸려면 `--dart-define=CAREON_API_BASE_URL=http://호스트:포트`를
추가합니다. Flutter 정적 분석과 테스트만 실행하려면 저장소 root에서
`python scripts/run_flutter_gates.py`를 사용합니다.

### 로컬 Vector DB 확인

다중 PGHD ablation index를 만든 뒤, 원본 벡터 숫자 대신 인덱스 정보·근거 청크·검색
점수를 사람이 읽기 쉬운 형태로 확인할 수 있습니다. 이 기능은 `candidate`와
`-ablation` 표기가 모두 있는 로컬 index만 읽으며 제품 RAG를 활성화하지 않습니다.

터미널에서 JSON, Markdown 또는 CSV로 확인하려면 다음 명령을 사용합니다.

```sh
.venv/bin/python scripts/inspect_vector_db.py --format markdown

.venv/bin/python scripts/inspect_vector_db.py \
  --query "외래 치료 중 열이 내렸다가 다시 발열이 발생한 경우" \
  --format json
```

기본 index ID는 `CAREON_MULTI_PGHD_V01_ABLATION`, 버전은
`multi-pghd-v0.1-ablation`입니다. 현재 로컬 index가 hashing으로 생성되었다면
`--provider hashing`을 추가합니다.
파일로 저장하려면 `--output /tmp/careon-vector-db.md`처럼 출력 경로를 지정합니다.

Flutter 화면에서 확인하려면 API를 ablation inspector 모드로 명시적으로 실행합니다.

```sh
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
uvicorn careon.api.app:create_default_app --factory --reload
```

그다음 Flutter Web 우측 상단의 `개발자 모드`로 이동해 `Vector DB 보기`를
선택합니다. 조회 API는
`GET /api/v1/ablation/vector-db`, `GET /api/v1/ablation/vector-db/chunks`,
`POST /api/v1/ablation/vector-db/search`입니다. 검색 입력은 합성 데이터로만
표시해야 하며, 실제 환자 정보는 입력하지 않습니다.

### 로컬 Ollama 전체 ablation 실행

메인 화면은 제품용 임상 API가 아니라 합성 데이터 전용 ablation API를 호출하는
다회차 채팅 UI입니다. Ollama에 구조화 추출 모델과 embedding 모델을 준비합니다.

```sh
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
```

저장소 root에서 Rule Engine, RAG inspector, 로컬 LLM을 함께 활성화합니다.

```sh
source .venv/bin/activate
CAREON_ABLATION_DEMO_ENABLED=true \
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
CAREON_ABLATION_LLM_MODEL=qwen3.5:4b \
uvicorn careon.api.app:create_default_app --factory --reload
```

별도 터미널에서 Flutter Web을 실행하고 `http://localhost:3000`을 엽니다.

```sh
cd frontend
flutter run -d chrome --web-port 3000
```

다음처럼 실제 대화와 유사한 합성 문진 흐름을 확인할 수 있습니다.

- 사용자 `열이 39도예요`: 체온과 발열 여부를 누적하고, 필요한 정보 한 가지만
  추가로 질문한다. 이 단계에서는 RAG를 실행하지 않는다.
- 사용자 `네`: 직전 질문에 대한 답으로 저장하고 이전 턴의 체온·발열 정보와 합쳐
  Rule Engine을 다시 평가한다.
- `호중구 감소가 있었어`처럼 자연스럽게 답해도 직전 질문의 문맥 안에서 별도
  yes/no 구조화 계약으로 해석한다. 모호하거나 관련 없는 답은 사실로 확정하지 않고
  같은 질문을 반복하지 않은 채 보류로 문진을 종료한다.
- 알려진 답과 충돌하는 Rule은 다음 질문을 고르기 전에 후보에서 제거한다. 따라서
  `발열은 없어`, `열이 39도예요 → 아니요`처럼 분기를 닫는 답 뒤에는 관계없는
  외래 치료·발열 재발 질문을 순회하지 않는다.
- `두통이 있어`처럼 현재 검토 범위에서 판단할 수 없는 입력은 의료 결론을 만들지
  않고 `out_of_scope`로 보류한다. 사용자 화면은 대화를 종료하지 않고 같은 세션에서
  발열·숨참·출혈·심한 피로 등 함께 나타난 다른 증상이나 변화를 입력하도록 요청한다.
- 판정 가능한 경우 사용자 화면에는 `확인된 내용`과 Rule Engine이 선택한
  `지금 해야 할 일`을 표시한다. 행동 문구는 LLM이나 RAG가 생성하지 않고
  `_workspace/fever-infection-fixed-actions-v0.1-ablation.json`의 고정 문구만 사용한다.
- 상단 `테스트 시나리오`에서 34개의 합성 채팅 스크립트를 선택하면 첫 문장이 입력되고,
  전송할 때마다 다음 문장이 자동으로 준비된다. 이 스크립트는 데모 동작 확인용이며
  의료 승인을 받은 Golden scenario가 아니다.
- Rule이 의료진 평가 필요 상태를 선택하고 RAG가 관련 locator를 검색하면
  `근거에서 확인한 정보`에 source-traceable 한국어 검토 초안을 표시한다. 검색이
  실패하거나 Rule source와 일치하지 않으면 이 정보는 생성하지 않는다.
- 같은 턴에서 확인 사실, 환자 입력 기록, 고정 조치와 검색 근거를 조립한
  `의료진 전달용 합성 요약`이 자동 생성된다. `보고서 보기`에서 Markdown을 확인하고
  복사할 수 있으며, 응답과 함께 SQLite 세션 기록에 저장된다.
- Rule ID, RAG locator·score, 추출 필드, 모델·artifact 버전과 trace ID는
  우측 상단의 별도 `개발자 모드`에서만 확인한다.
- 사용자용 오류 메시지는 기술 코드를 노출하지 않고, 오류 코드는 개발자
  모드에서만 확인한다.

한 세션 안의 사용자·도우미 메시지는 SQLite에 순서대로 저장되며, 새로고침 전까지
화면에도 누적됩니다. 상단의 `새 대화 시작`으로 로컬 대화와 개발자 기록을 초기화할
수 있습니다. RAG는 판정 근거를 검색하지만 행동 문구를 만들거나 바꾸지 않습니다.
`urgent_evaluation` 같은 상태값과 연결된 고정 조치는 합성 ablation 검증용이며,
제품용 의료 문구 승인이나 실제 서비스 활성화를 의미하지 않습니다. 기본 제품 API의
`configuration_blocked` 상태도 그대로 유지됩니다.

코드를 변경한 뒤 화면이 이전 동작을 계속 보이면 backend를 `--reload`로 다시
실행하고 새 대화를 시작합니다. 실행 중인 프로세스는 다음 응답의
`process_started_at`과 `conversation_policy`로 구분할 수 있습니다.

```sh
curl http://127.0.0.1:8000/health
```

### 다중 PGHD 비교 평가 재현

Flutter와 평가기가 함께 읽는 단일 원본은
`data/ablation/scenarios/multi-pghd-v0.1.json`입니다. Ollama가 실행 중인 상태에서
빠른 4개 smoke와 전체 34개 평가를 실행합니다.

```sh
.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --smoke \
  --output data/ablation/results/multi-pghd-ollama-smoke-v0.1.json

.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --output data/ablation/results/multi-pghd-ollama-full-v0.1.json
```

평가는 같은 입력으로 `LLM only`, `LLM + RAG`, `LLM + Rule Engine + RAG 안전 통제`를
비교합니다. 2026-07-20에 저장한 기존 32개 결과에서 안전 통제 변형은 32/32
overall exact, source locator recall 100%, 고위험 누락 0건, 잘못된 행동
0건이었습니다. 현재 34개 suite의 전체 결과는 재실행해 별도 스냅샷으로 저장해야
합니다. 실행 환경과 모델의 비결정성 때문에 재실행 수치는 달라질 수 있으며, 이
결과는 임상 성능을 증명하지 않습니다.

## 면책

이 저장소의 결과물은 연구·교육·공모전용 프로토타입입니다. 실제 의료적 판단, 진단, 치료 또는 응급상황 대응을 대신하지 않습니다.
